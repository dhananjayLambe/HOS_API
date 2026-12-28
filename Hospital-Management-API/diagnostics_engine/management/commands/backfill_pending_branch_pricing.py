"""
Snapshot assigned-branch prices onto diagnostic order items created without a branch.

Consultation orders start with price_snapshot 0 and pricing_pending_branch.
After routing assigns a branch, this command writes the branch quote and
recomputes order totals.

Usage:
  python manage.py backfill_pending_branch_pricing
  python manage.py backfill_pending_branch_pricing --dry-run
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from diagnostics_engine.domain.pending_branch_pricing import apply_pending_branch_pricing
from diagnostics_engine.models.orders import DiagnosticOrder, DiagnosticOrderItem


class Command(BaseCommand):
    help = "Snapshot branch prices onto assigned orders that still have pricing_pending_branch."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report counts only; do not write.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        order_ids = (
            DiagnosticOrderItem.objects.filter(
                deleted_at__isnull=True,
                metadata_snapshot__pricing_pending_branch=True,
                order__branch_id__isnull=False,
            )
            .values_list("order_id", flat=True)
            .distinct()
        )
        orders = (
            DiagnosticOrder.objects.filter(pk__in=order_ids)
            .select_related("branch")
            .order_by("created_at")
        )

        updated_orders = 0
        updated_items = 0
        failed = 0
        for order in orders.iterator(chunk_size=100):
            try:
                with transaction.atomic():
                    count = apply_pending_branch_pricing(order, order.branch)
                    if dry_run:
                        transaction.set_rollback(True)
            except Exception as exc:
                failed += 1
                self.stderr.write(f"FAILED {order.order_number}: {exc}")
                continue
            if count:
                updated_orders += 1
                updated_items += count
                self.stdout.write(f"{order.order_number}: snapshotted {count} item(s)")

        self.stdout.write(
            self.style.SUCCESS(
                f"{'Dry-run: ' if dry_run else ''}"
                f"orders={updated_orders} items={updated_items} failed={failed}"
            )
        )
