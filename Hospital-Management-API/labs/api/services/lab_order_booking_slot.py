"""Lab-scoped preferred date/slot writes for diagnostic order drawers."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from django.db import transaction
from django.utils import timezone

from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabCollectionRequest, LabVisitAppointment

BOOKING_SLOT_KEY = "booking_slot"
BOOKING_SLOT_OPTIONS = (
    "8 AM - 10 AM",
    "10 AM - 12 PM",
    "12 PM - 2 PM",
    "2 PM - 4 PM",
    "4 PM - 6 PM",
    "Flexible",
)
EDITABLE_ASSIGNMENT_STATUSES = {
    LabAssignmentStatus.PENDING,
    LabAssignmentStatus.ACCEPTED,
}


class BookingSlotError(ValueError):
    """Invalid booking-slot write."""

    def __init__(self, message: str, *, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _require_editable(assignment) -> None:
    if assignment.status not in EDITABLE_ASSIGNMENT_STATUSES:
        raise BookingSlotError(
            "Preferred slot can be updated only while the assignment is pending or accepted.",
            status_code=409,
        )


def parse_preferred_date(value: Any) -> date:
    raw = str(value or "").strip()
    if not raw:
        raise BookingSlotError("Preferred date is required.")
    try:
        parsed = datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError as exc:
        raise BookingSlotError("Preferred date must be YYYY-MM-DD.") from exc
    if parsed < timezone.localdate():
        raise BookingSlotError("Preferred date cannot be in the past.")
    return parsed


def parse_preferred_slot(value: Any) -> str:
    raw = str(value or "").strip()
    if raw not in BOOKING_SLOT_OPTIONS:
        raise BookingSlotError("Preferred slot is not a supported time window.")
    return raw


def booking_slot_for_order(order) -> dict[str, str] | None:
    meta = getattr(order, "operational_metadata", None) or {}
    if not isinstance(meta, dict):
        return None
    raw = meta.get(BOOKING_SLOT_KEY)
    if not isinstance(raw, dict):
        return None
    preferred_date = str(raw.get("preferred_date") or "").strip()
    preferred_slot = str(raw.get("preferred_slot") or "").strip()
    if not preferred_date or not preferred_slot:
        return None
    return {"preferred_date": preferred_date, "preferred_slot": preferred_slot}


def preferred_slot_payload_for_order(order) -> dict[str, str | None]:
    """Structured preferred date/slot for list and assignment detail rows."""
    mode = order.sample_collection_mode or "lab"
    if mode == "home":
        collection = getattr(order, "collection_request", None)
        if collection is not None:
            slot_date = collection.preferred_date
            slot_text = (collection.preferred_slot or "").strip()
            if slot_text:
                return {
                    "preferred_date": slot_date.isoformat() if slot_date else None,
                    "preferred_slot": slot_text,
                }
    else:
        visit = getattr(order, "visit_appointment", None)
        if visit is not None:
            slot_date = visit.appointment_date
            slot_text = (visit.appointment_slot or "").strip()
            if slot_text:
                return {
                    "preferred_date": slot_date.isoformat() if slot_date else None,
                    "preferred_slot": slot_text,
                }

    booking = booking_slot_for_order(order)
    if booking:
        return {
            "preferred_date": booking["preferred_date"],
            "preferred_slot": booking["preferred_slot"],
        }
    return {"preferred_date": None, "preferred_slot": None}


def format_preferred_slot_label(preferred_date: str | None, preferred_slot: str | None) -> str:
    if preferred_date and preferred_slot:
        try:
            parsed = datetime.strptime(preferred_date, "%Y-%m-%d").date()
        except ValueError:
            return f"{preferred_date} {preferred_slot}"
        return f"{parsed.strftime('%d %b %Y')} {preferred_slot}"
    if preferred_slot:
        return preferred_slot
    return "—"


def save_booking_slot(assignment, payload: dict[str, Any]) -> dict[str, str]:
    """Save preferred date/slot for a pending or accepted assignment."""
    _require_editable(assignment)
    preferred_date = parse_preferred_date(payload.get("preferred_date"))
    preferred_slot = parse_preferred_slot(payload.get("preferred_slot"))
    order = assignment.diagnostic_order
    snapshot = {
        "preferred_date": preferred_date.isoformat(),
        "preferred_slot": preferred_slot,
    }

    with transaction.atomic():
        meta = dict(order.operational_metadata or {})
        meta[BOOKING_SLOT_KEY] = snapshot
        order.operational_metadata = meta
        order.save(update_fields=["operational_metadata", "updated_at"])

        mode = order.sample_collection_mode or "lab"
        if mode == "home":
            collection = LabCollectionRequest.objects.filter(diagnostic_order=order).first()
            if collection is not None:
                collection.preferred_date = preferred_date
                collection.preferred_slot = preferred_slot
                collection.save(update_fields=["preferred_date", "preferred_slot", "updated_at"])
        else:
            visit = LabVisitAppointment.objects.filter(diagnostic_order=order).first()
            if visit is not None:
                visit.appointment_date = preferred_date
                visit.appointment_slot = preferred_slot
                visit.save(update_fields=["appointment_date", "appointment_slot", "updated_at"])

    return snapshot


def delete_booking_slot(assignment) -> None:
    """Clear the saved preferred date/slot for a pending or accepted assignment."""
    _require_editable(assignment)
    order = assignment.diagnostic_order

    with transaction.atomic():
        meta = dict(order.operational_metadata or {})
        meta.pop(BOOKING_SLOT_KEY, None)
        order.operational_metadata = meta
        order.save(update_fields=["operational_metadata", "updated_at"])

        mode = order.sample_collection_mode or "lab"
        if mode == "home":
            collection = LabCollectionRequest.objects.filter(diagnostic_order=order).first()
            if collection is not None:
                collection.preferred_slot = ""
                collection.save(update_fields=["preferred_slot", "updated_at"])
        else:
            visit = LabVisitAppointment.objects.filter(diagnostic_order=order).first()
            if visit is not None:
                visit.appointment_slot = ""
                visit.save(update_fields=["appointment_slot", "updated_at"])
