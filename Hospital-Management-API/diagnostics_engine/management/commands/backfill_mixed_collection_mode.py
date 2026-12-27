"""
Recompute home/visit collection mode for pending lab assignments.

Home collection is valid only when every order item is home-eligible.
Pending mixed HOME orders are rewritten to lab/Visit. Accepted orders are
listed for manual review and are not rewritten.

Usage:
  python manage.py backfill_mixed_collection_mode
  python manage.py backfill_mixed_collection_mode --dry-run
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from diagnostics_engine.domain.investigation_resolution import (
    collection_mode_from_eligibility,
    recompute_order_collection_eligibility,
)
from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabOrderAssignment


ACCEPTED_LIKE = (
    LabAssignmentStatus.ACCEPTED,
    LabAssignmentStatus.IN_PROGRESS,
    LabAssignmentStatus.COMPLETED,
)


class Command(BaseCommand):
    help = "Backfill pending mixed HOME diagnostic orders to Visit after ALL-items eligibility."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report counts only; do not write.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        pending = (
            LabOrderAssignment.objects.filter(
                status=LabAssignmentStatus.PENDING,
                is_deleted=False,
            )
            .select_related("diagnostic_order", "lab_branch")
            .order_by("assigned_at")
        )

        rewritten = 0
        unchanged = 0
        for assignment in pending.iterator(chunk_size=200):
            order = assignment.diagnostic_order
            previous_mode = order.sample_collection_mode or "lab"
            with transaction.atomic():
                next_mode = recompute_order_collection_eligibility(order, assignment.lab_branch)
                if dry_run:
                    transaction.set_rollback(True)
            order.refresh_from_db()
            if previous_mode != next_mode:
                rewritten += 1
                self.stdout.write(
                    f"PENDING {order.order_number}: {previous_mode} -> {next_mode}"
                )
            else:
                unchanged += 1

        review = []
        accepted = (
            LabOrderAssignment.objects.filter(
                status__in=ACCEPTED_LIKE,
                is_deleted=False,
            )
            .select_related("diagnostic_order", "lab_branch")
            .order_by("assigned_at")
        )
        for assignment in accepted.iterator(chunk_size=200):
            order = assignment.diagnostic_order
            stored = order.sample_collection_mode or "lab"
            flags = [
                bool(item.is_home_collection_eligible)
                for item in order.items.filter(deleted_at__isnull=True)
            ]
            required = collection_mode_from_eligibility(flags)
            if stored == "home" and required != "home":
                review.append(order.order_number)

        self.stdout.write(
            self.style.SUCCESS(
                f"{'Dry-run: ' if dry_run else ''}"
                f"pending rewritten={rewritten} unchanged={unchanged} "
                f"accepted_manual_review={len(review)}"
            )
        )
        for order_number in review:
            self.stdout.write(f"ACCEPTED review {order_number}: stored HOME, mixed eligibility")
