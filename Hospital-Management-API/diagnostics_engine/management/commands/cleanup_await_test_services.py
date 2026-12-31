"""
Soft-remove leftover Await test services from the active catalogue.

These rows were created by workspace seed/test helpers, not by the CSV master files.

Usage:
  python manage.py cleanup_await_test_services --dry-run
  python manage.py cleanup_await_test_services
"""

from django.core.management.base import BaseCommand

from diagnostics_engine.services.catalog_import.cleanup_await_test_services import (
    cleanup_await_test_services,
)


class Command(BaseCommand):
    help = "Soft-deactivate leftover Await catalogue services created by test/seed data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report matching Await services only; do not write.",
        )

    def handle(self, *args, **options):
        dry_run = bool(options["dry_run"])
        result = cleanup_await_test_services(dry_run=dry_run)
        prefix = "Dry-run: " if dry_run else ""
        self.stdout.write(
            f"{prefix}Await services: {result.services}; leftover categories: {result.categories}"
        )
        for code in result.service_codes:
            self.stdout.write(f"  {code}")
