"""
Soft-remove leftover Perf Panel test services from the active catalogue.

These rows were created by workspace performance seed helpers, not by the CSV master files.

Usage:
  python manage.py cleanup_perf_panel_test_services --dry-run
  python manage.py cleanup_perf_panel_test_services
"""

from django.core.management.base import BaseCommand

from diagnostics_engine.services.catalog_import.cleanup_await_test_services import (
    cleanup_perf_panel_test_services,
)


class Command(BaseCommand):
    help = "Soft-deactivate leftover Perf Panel catalogue services created by performance seed data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report matching Perf Panel services only; do not write.",
        )

    def handle(self, *args, **options):
        dry_run = bool(options["dry_run"])
        result = cleanup_perf_panel_test_services(dry_run=dry_run)
        prefix = "Dry-run: " if dry_run else ""
        self.stdout.write(
            f"{prefix}Perf Panel services: {result.services}; leftover categories: {result.categories}"
        )
        for code in result.service_codes:
            self.stdout.write(f"  {code}")
