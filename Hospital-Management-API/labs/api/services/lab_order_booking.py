"""Lab-order payment display and patient confirmation of the collected amount."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from labs.choices.workflow import LabAssignmentStatus

CONFIRMATION_REQUIRED = "Patient confirmation of the collected amount is required."
CONFIRMATION_MISMATCH = "Patient confirmation must match the collected amount."


class BookingError(ValueError):
    """Invalid booking write or incomplete accept."""

    def __init__(self, message: str, *, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _money(value: Decimal | int | float | str | None) -> str:
    amount = Decimal(str(value or "0")).quantize(Decimal("0.01"))
    return f"{amount:.2f}"


def _active_items(order):
    if hasattr(order, "_prefetched_objects_cache") and "items" in order._prefetched_objects_cache:
        return [item for item in order.items.all() if item.deleted_at is None]
    return list(order.items.filter(deleted_at__isnull=True).order_by("display_order", "created_at"))


def _markup_percent() -> Decimal:
    return Decimal(str(getattr(settings, "MARKETPLACE_DISPLAY_MRP_MARKUP_PERCENT", 15)))


def display_amounts_for_collected(collected: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    """Return collected, display MRP, and display discount for a selling total."""
    collected = Decimal(str(collected or "0")).quantize(Decimal("0.01"))
    mrp = (collected * (Decimal("1") + (_markup_percent() / Decimal("100")))).quantize(Decimal("0.01"))
    discount = (mrp - collected).quantize(Decimal("0.01"))
    return collected, mrp, discount


def payment_for_order(order) -> dict[str, Any]:
    """Display payment totals. Collected amount is the sum of commercial line snapshots."""
    lines = []
    collected = Decimal("0.00")
    mrp_total = Decimal("0.00")
    discount_total = Decimal("0.00")
    for item in _active_items(order):
        price = Decimal(str(item.price_snapshot or "0")).quantize(Decimal("0.01"))
        line_collected, line_mrp, line_discount = display_amounts_for_collected(price)
        collected += line_collected
        mrp_total += line_mrp
        discount_total += line_discount
        lines.append(
            {
                "name": item.name_snapshot,
                "selling_price": _money(line_collected),
                "collected_amount": _money(line_collected),
                "mrp": _money(line_mrp),
                "discount_amount": _money(line_discount),
            }
        )
    if not lines:
        collected = Decimal(
            str(getattr(order, "final_amount", None) or getattr(order, "total_amount_snapshot", 0) or "0")
        )
        collected, mrp_total, discount_total = display_amounts_for_collected(collected)
    else:
        collected = collected.quantize(Decimal("0.01"))
        mrp_total = mrp_total.quantize(Decimal("0.01"))
        discount_total = discount_total.quantize(Decimal("0.01"))

    return {
        "lines": lines,
        "collected_amount": _money(collected),
        "mrp": _money(mrp_total),
        "discount_amount": _money(discount_total),
        "currency": "INR",
    }


def collected_amount_decimal(order) -> Decimal:
    return Decimal(payment_for_order(order)["collected_amount"])


def payment_payload_for_assignment(assignment) -> dict[str, Any]:
    order = assignment.diagnostic_order
    agreed_amount = order.patient_agreed_amount
    return {
        "payment": payment_for_order(order),
        "patient_agreed_to_booking": bool(order.patient_agreed_to_booking),
        "patient_agreed_amount": _money(agreed_amount) if agreed_amount is not None else None,
    }


def confirmation_blocker(order) -> str | None:
    if not order.patient_agreed_to_booking:
        return CONFIRMATION_REQUIRED
    agreed = order.patient_agreed_amount
    collected = collected_amount_decimal(order)
    if agreed is None or Decimal(str(agreed)).quantize(Decimal("0.01")) != collected:
        return CONFIRMATION_MISMATCH
    return None


def assert_patient_confirmed_for_accept(assignment) -> None:
    blocker = confirmation_blocker(assignment.diagnostic_order)
    if blocker:
        raise BookingError(blocker, status_code=400)


def save_patient_confirmation(assignment, payload: dict[str, Any]) -> None:
    """Record or clear patient agreement to the collected amount. Price fields are ignored."""
    if assignment.status != LabAssignmentStatus.PENDING:
        raise BookingError(
            "Patient confirmation can be updated only while the assignment is pending.",
            status_code=409,
        )
    if "patient_agreed_to_booking" not in payload:
        raise BookingError("patient_agreed_to_booking is required.")

    agreed = bool(payload.get("patient_agreed_to_booking"))
    order = assignment.diagnostic_order
    with transaction.atomic():
        order = type(order).objects.select_for_update().get(pk=order.pk)
        order.patient_agreed_to_booking = agreed
        if agreed:
            order.patient_agreed_at = timezone.now()
            order.patient_agreed_amount = collected_amount_decimal(order)
        else:
            order.patient_agreed_at = None
            order.patient_agreed_amount = None
        order.save(
            update_fields=[
                "patient_agreed_to_booking",
                "patient_agreed_at",
                "patient_agreed_amount",
                "updated_at",
            ]
        )
        assignment.diagnostic_order = order
