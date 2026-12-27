"""Provision LabCollectionRequest for home-collection logistics (order-level only)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.db import transaction
from django.utils import timezone

from labs.choices.workflow import CollectionStatus
from labs.models import LabCollectionRequest

if TYPE_CHECKING:
    from diagnostics_engine.models.orders import DiagnosticOrder
    from labs.models import LabOrderAssignment


class ProvisioningError(ValueError):
    """Invalid provisioning context (mode, assignment, or workflow state)."""


def build_address_snapshot_from_order(order: DiagnosticOrder) -> dict:
    """Immutable address JSON for collection logistics (no live FK to patient address)."""
    from labs.api.services.lab_order_booking_address import (
        booking_address_for_order,
        format_patient_address,
        snapshot_from_patient_address,
    )
    from diagnostics_engine.services.routing.routing_helpers import resolve_patient_address

    booking = booking_address_for_order(order)
    if isinstance(booking, dict) and format_patient_address(booking):
        snapshot = {
            key: booking.get(key)
            for key in (
                "patient_address_id",
                "address_type",
                "address_line_1",
                "city",
                "state",
                "country",
                "pincode",
                "area",
                "landmark",
            )
            if booking.get(key)
        }
        if snapshot.get("address_line_1") or snapshot.get("pincode"):
            return snapshot

    address = resolve_patient_address(order.patient_profile)
    if address is not None:
        return snapshot_from_patient_address(address)
    return {}


def preferred_slot_from_order(order: DiagnosticOrder) -> tuple:
    """Return (preferred_date, preferred_slot label)."""
    from datetime import datetime

    from labs.api.services.lab_order_booking_slot import booking_slot_for_order

    booking = booking_slot_for_order(order)
    if booking:
        try:
            parsed = datetime.strptime(booking["preferred_date"], "%Y-%m-%d").date()
            return parsed, booking["preferred_slot"][:30]
        except ValueError:
            pass

    today = timezone.localdate()
    slot_label = "Flexible"
    if order.scheduled_at:
        local = timezone.localtime(order.scheduled_at)
        today = local.date()
        slot_label = local.strftime("%I:%M %p").lstrip("0")
    meta = getattr(order, "operational_metadata", None) or {}
    if isinstance(meta, dict):
        slot_label = (
            meta.get("preferred_slot")
            or meta.get("collection_slot")
            or meta.get("home_collection_slot")
            or slot_label
        )
    return today, str(slot_label)[:30]


def ensure_lab_collection_request(
    *,
    assignment: LabOrderAssignment,
) -> tuple[LabCollectionRequest, bool]:
    """
    Idempotent: one LabCollectionRequest per diagnostic order (home logistics only).

    Does not create test executions, mutate assignment status, or handle transitions.
    """
    order = assignment.diagnostic_order
    if (order.sample_collection_mode or "lab") != "home":
        raise ProvisioningError(
            "LabCollectionRequest can only be provisioned for home sample collection orders.",
        )

    preferred_date, preferred_slot = preferred_slot_from_order(order)
    provision_metadata = {
        "provisioned_from_assignment_id": str(assignment.id),
        "provisioned_by": "system",
    }

    with transaction.atomic():
        collection, created = LabCollectionRequest.objects.get_or_create(
            diagnostic_order=order,
            defaults={
                "lab_branch": assignment.lab_branch,
                "collection_status": CollectionStatus.PENDING,
                "collection_type": "HOME",
                "preferred_date": preferred_date,
                "preferred_slot": preferred_slot,
                "address_snapshot": build_address_snapshot_from_order(order),
                "metadata": provision_metadata,
            },
        )
        if not created:
            if collection.lab_branch_id != assignment.lab_branch_id:
                collection.lab_branch = assignment.lab_branch
                collection.save(update_fields=["lab_branch", "updated_at"])

    return collection, created
