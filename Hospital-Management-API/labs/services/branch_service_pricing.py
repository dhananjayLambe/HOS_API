"""Branch test pricing writes with versioned selling/cost price history."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from diagnostics_engine.models.choices import CommissionType
from labs.models.branch_pricing import BranchServicePricing


def active_pricing_row(branch, service) -> BranchServicePricing | None:
    return (
        BranchServicePricing.objects.filter(
            branch=branch,
            service=service,
            is_deleted=False,
            is_active=True,
        )
        .order_by("-updated_at")
        .first()
    )


def _phase1_snapshots(selling_price: Decimal, cost_price: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    return cost_price, Decimal("0"), selling_price - cost_price


def _as_decimal(value) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(str(value))


@transaction.atomic
def apply_branch_service_pricing(
    branch,
    service,
    *,
    selling_price=None,
    cost_price=None,
    report_delivery_hours=None,
    home_collection_supported=None,
    is_available=None,
    valid_from: date | None = None,
    valid_to: date | None = None,
    remarks: str | None = None,
    actor=None,
    dry_run: bool = False,
) -> tuple[str, BranchServicePricing | None, dict[str, Any]]:
    """Create, update, version, or hide a branch test price.

    Selling or cost price changes close the current active row and create a new
    active version. Availability, TAT, and home-collection-only changes update
    the current row. ``is_available=False`` hides the row and does not delete it.
    """
    existing = active_pricing_row(branch, service)
    effective = valid_from or timezone.now().date()
    history: dict[str, Any] = {}

    if is_available is False:
        if existing is None:
            return "skipped", None, history
        if existing.is_available is False:
            return "unchanged", existing, history
        history = {
            "previous_is_available": True,
            "new_is_available": False,
            "previous_selling_price": str(existing.selling_price),
            "new_selling_price": str(existing.selling_price),
            "previous_cost_price": str(existing.cost_price) if existing.cost_price is not None else None,
            "new_cost_price": str(existing.cost_price) if existing.cost_price is not None else None,
        }
        if dry_run:
            return "deactivated", existing, history
        existing.is_available = False
        if actor is not None:
            existing.updated_by = actor
        existing.save(update_fields=["is_available", "updated_by", "updated_at"])
        return "deactivated", existing, history

    selling = _as_decimal(selling_price)
    cost = _as_decimal(cost_price)

    if existing is None:
        if is_available is None:
            return "skipped", None, history
        if selling is None or cost is None:
            raise ValueError("selling_price and cost_price are required to create pricing.")
        if selling <= 0:
            raise ValueError("Selling price must be positive.")
        if cost < 0:
            raise ValueError("cost_price must be >= 0")
        if selling < cost:
            raise ValueError("selling_price must be >= cost_price")
        lab_payout, doctor_snap, platform_snap = _phase1_snapshots(selling, cost)
        metadata = {}
        if remarks:
            metadata["remarks"] = remarks
        history = {
            "previous_selling_price": None,
            "new_selling_price": str(selling),
            "previous_cost_price": None,
            "new_cost_price": str(cost),
            "previous_is_available": None,
            "new_is_available": True if is_available is None else bool(is_available),
            "previous_report_delivery_hours": None,
            "new_report_delivery_hours": report_delivery_hours or getattr(service, "tat_hours_default", 24) or 24,
            "previous_home_collection_supported": None,
            "new_home_collection_supported": bool(home_collection_supported)
            if home_collection_supported is not None
            else bool(getattr(service, "home_collection_possible", False)),
        }
        if dry_run:
            return "created", None, history
        row = BranchServicePricing.objects.create(
            branch=branch,
            service=service,
            selling_price=selling,
            cost_price=cost,
            platform_margin_type=CommissionType.FLAT,
            platform_margin_value=Decimal("0"),
            doctor_commission_type=CommissionType.FLAT,
            doctor_commission_value=Decimal("0"),
            valid_from=effective,
            valid_to=valid_to,
            is_active=True,
            is_available=True if is_available is None else bool(is_available),
            home_collection_supported=bool(home_collection_supported)
            if home_collection_supported is not None
            else bool(getattr(service, "home_collection_possible", False)),
            report_delivery_hours=report_delivery_hours or getattr(service, "tat_hours_default", 24) or 24,
            metadata=metadata,
            lab_payout_snapshot=lab_payout,
            doctor_margin_snapshot=doctor_snap,
            platform_margin_snapshot=platform_snap,
            currency="INR",
            created_by=actor,
            updated_by=actor,
        )
        return "created", row, history

    next_selling = selling if selling is not None else existing.selling_price
    next_cost = cost if cost is not None else existing.cost_price
    if next_selling <= 0:
        raise ValueError("Selling price must be positive.")
    if next_cost is not None and next_cost < 0:
        raise ValueError("cost_price must be >= 0")
    if next_cost is not None and next_selling < next_cost:
        raise ValueError("selling_price must be >= cost_price")
    next_tat = (
        report_delivery_hours if report_delivery_hours is not None else existing.report_delivery_hours
    )
    next_home = (
        bool(home_collection_supported)
        if home_collection_supported is not None
        else existing.home_collection_supported
    )
    next_available = existing.is_available if is_available is None else bool(is_available)
    next_valid_from = valid_from or existing.valid_from
    next_valid_to = existing.valid_to if valid_to is None else valid_to
    metadata = dict(existing.metadata or {})
    if remarks is not None:
        if remarks:
            metadata["remarks"] = remarks
        else:
            metadata.pop("remarks", None)

    price_changed = next_selling != existing.selling_price or next_cost != existing.cost_price
    other_changed = (
        next_tat != existing.report_delivery_hours
        or next_home != existing.home_collection_supported
        or next_available != existing.is_available
        or next_valid_from != existing.valid_from
        or next_valid_to != existing.valid_to
        or metadata != (existing.metadata or {})
    )
    if not price_changed and not other_changed:
        return "unchanged", existing, history

    history = {
        "previous_selling_price": str(existing.selling_price),
        "previous_cost_price": str(existing.cost_price) if existing.cost_price is not None else None,
        "new_selling_price": str(next_selling),
        "new_cost_price": str(next_cost) if next_cost is not None else None,
        "previous_is_available": existing.is_available,
        "new_is_available": next_available,
        "previous_report_delivery_hours": existing.report_delivery_hours,
        "new_report_delivery_hours": next_tat,
        "previous_home_collection_supported": existing.home_collection_supported,
        "new_home_collection_supported": next_home,
        "effective_date": str(effective if price_changed else next_valid_from),
    }

    if dry_run:
        return "updated", existing, history

    if price_changed:
        close_on = effective - timedelta(days=1)
        if close_on < existing.valid_from:
            close_on = existing.valid_from
        existing.is_active = False
        existing.valid_to = close_on
        if actor is not None:
            existing.updated_by = actor
        existing.save(update_fields=["is_active", "valid_to", "updated_by", "updated_at"])
        lab_payout, doctor_snap, platform_snap = _phase1_snapshots(next_selling, next_cost or Decimal("0"))
        row = BranchServicePricing.objects.create(
            branch=branch,
            service=service,
            selling_price=next_selling,
            cost_price=next_cost,
            platform_margin_type=existing.platform_margin_type,
            platform_margin_value=existing.platform_margin_value,
            doctor_commission_type=existing.doctor_commission_type,
            doctor_commission_value=existing.doctor_commission_value,
            valid_from=effective,
            valid_to=next_valid_to,
            is_active=True,
            is_available=next_available,
            home_collection_supported=next_home,
            report_delivery_hours=next_tat,
            metadata=metadata,
            lab_payout_snapshot=lab_payout,
            doctor_margin_snapshot=doctor_snap,
            platform_margin_snapshot=platform_snap,
            currency=existing.currency or "INR",
            created_by=actor,
            updated_by=actor,
        )
        return "updated", row, history

    existing.report_delivery_hours = next_tat
    existing.home_collection_supported = next_home
    existing.is_available = next_available
    existing.valid_from = next_valid_from
    existing.valid_to = next_valid_to
    existing.metadata = metadata
    if actor is not None:
        existing.updated_by = actor
    existing.save()
    return "updated", existing, history
