"""Cleanup leftover Await catalogue services without deleting order history."""

from __future__ import annotations

import uuid

from django.test import TestCase
from django.utils import timezone

from diagnostics_engine.models.catalog import DiagnosticCategory, DiagnosticServiceMaster
from diagnostics_engine.services.catalog_import.cleanup_await_test_services import (
    cleanup_await_test_services,
    cleanup_booking_test_services,
    cleanup_perf_panel_test_services,
)


class CleanupAwaitTestServicesTests(TestCase):
    def _service(self, *, name: str, code: str | None = None) -> DiagnosticServiceMaster:
        suffix = uuid.uuid4().hex[:6]
        category = DiagnosticCategory.objects.create(name=f"Cat {suffix}", code=f"C-{suffix}")
        return DiagnosticServiceMaster.objects.create(
            code=code or f"svc_{suffix}",
            name=name,
            category=category,
        )

    def test_dry_run_does_not_change_rows(self):
        await_svc = self._service(name="Await 9")
        real_svc = self._service(name="Complete Blood Count", code="LAB-CBC-CLEAN")
        result = cleanup_await_test_services(dry_run=True)
        self.assertEqual(result.services, 1)
        await_svc.refresh_from_db()
        real_svc.refresh_from_db()
        self.assertTrue(await_svc.is_active)
        self.assertIsNone(await_svc.deleted_at)
        self.assertTrue(real_svc.is_active)

    def test_cleanup_soft_deactivates_await_services_only(self):
        await_svc = self._service(name="Await 9")
        other_svc = self._service(name="Perf Panel 0")
        real_svc = self._service(name="HbA1c", code="LAB-HBA1C-CLEAN")
        result = cleanup_await_test_services(dry_run=False)
        self.assertEqual(result.services, 1)
        await_svc.refresh_from_db()
        other_svc.refresh_from_db()
        real_svc.refresh_from_db()
        self.assertFalse(await_svc.is_active)
        self.assertIsNotNone(await_svc.deleted_at)
        self.assertTrue(other_svc.is_active)
        self.assertTrue(real_svc.is_active)
        await_svc.category.refresh_from_db()
        self.assertFalse(await_svc.category.is_active)
        self.assertIsNotNone(await_svc.category.deleted_at)
        self.assertTrue(DiagnosticServiceMaster.objects.filter(pk=await_svc.pk).exists())
        self.assertLessEqual(await_svc.deleted_at, timezone.now())

    def test_cleanup_soft_deactivates_booking_test_only(self):
        booking_svc = self._service(name="Booking Test")
        await_svc = self._service(name="Await 9")
        real_svc = self._service(name="HbA1c", code="LAB-HBA1C-BOOKING")
        result = cleanup_booking_test_services(dry_run=False)
        self.assertEqual(result.services, 1)
        booking_svc.refresh_from_db()
        await_svc.refresh_from_db()
        real_svc.refresh_from_db()
        self.assertFalse(booking_svc.is_active)
        self.assertIsNotNone(booking_svc.deleted_at)
        self.assertTrue(await_svc.is_active)
        self.assertTrue(real_svc.is_active)
        booking_svc.category.refresh_from_db()
        self.assertFalse(booking_svc.category.is_active)
        self.assertTrue(DiagnosticServiceMaster.objects.filter(pk=booking_svc.pk).exists())

    def test_cleanup_soft_deactivates_perf_panel_series_only(self):
        panel_one = self._service(name="Perf Panel 1")
        panel_zero = self._service(name="Perf Panel 0")
        booking_svc = self._service(name="Booking Test")
        real_svc = self._service(name="HbA1c", code="LAB-HBA1C-PERF")
        result = cleanup_perf_panel_test_services(dry_run=False)
        self.assertEqual(result.services, 2)
        panel_one.refresh_from_db()
        panel_zero.refresh_from_db()
        booking_svc.refresh_from_db()
        real_svc.refresh_from_db()
        self.assertFalse(panel_one.is_active)
        self.assertIsNotNone(panel_one.deleted_at)
        self.assertFalse(panel_zero.is_active)
        self.assertTrue(booking_svc.is_active)
        self.assertTrue(real_svc.is_active)
        self.assertTrue(DiagnosticServiceMaster.objects.filter(pk=panel_one.pk).exists())
