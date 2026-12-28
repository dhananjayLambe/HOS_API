"""Write assigned-branch quotes onto order items created before a lab branch existed."""

from __future__ import annotations

from decimal import Decimal

from diagnostics_engine.domain.order_creation import DiagnosticOrderCreationService
from diagnostics_engine.domain.pricing import PricingQuoteService
from diagnostics_engine.models.choices import OrderLineType
from diagnostics_engine.models.orders import DiagnosticOrder
from labs.models import LabBranch


def apply_pending_branch_pricing(order: DiagnosticOrder, branch: LabBranch | None = None) -> int:
    """Snapshot branch quotes for active items still marked pricing_pending_branch.

    Items that already have a booking snapshot are left unchanged.
    Returns the number of items updated.
    """
    branch = branch or getattr(order, "branch", None)
    if branch is None:
        return 0

    updated = 0
    items = order.items.filter(deleted_at__isnull=True).select_related("service", "diagnostic_package")
    for item in items:
        meta = dict(item.metadata_snapshot or {})
        if not meta.get("pricing_pending_branch"):
            continue

        if item.line_type == OrderLineType.PACKAGE or item.diagnostic_package_id:
            quote = PricingQuoteService.quote_package_line(branch, item.diagnostic_package)
            item.price_snapshot = quote["selling_price"]
            item.platform_earning_snapshot = quote.get("platform_margin_value") or Decimal("0.00")
            item.doctor_earning_snapshot = quote.get("doctor_commission_value") or Decimal("0.00")
            item.lab_payout_snapshot = quote.get("lab_payout_snapshot") or Decimal("0.00")
            item.is_price_derived = bool(quote.get("is_price_derived"))
        else:
            quote = PricingQuoteService.quote_service_line(branch, item.service)
            item.price_snapshot = quote["selling_price"]
            item.platform_earning_snapshot = quote["platform_earning_snapshot"]
            item.doctor_earning_snapshot = quote["doctor_earning_snapshot"]
            item.lab_payout_snapshot = quote["lab_payout_snapshot"]
            item.is_price_derived = False

        meta.pop("pricing_pending_branch", None)
        item.metadata_snapshot = meta
        item.save(
            update_fields=[
                "price_snapshot",
                "platform_earning_snapshot",
                "doctor_earning_snapshot",
                "lab_payout_snapshot",
                "is_price_derived",
                "metadata_snapshot",
                "updated_at",
            ]
        )
        updated += 1

    if updated:
        DiagnosticOrderCreationService._calculate_totals(order)
    return updated
