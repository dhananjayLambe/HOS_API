"""Profile seed must reuse master catalogue services instead of creating leftovers."""

from __future__ import annotations

from types import SimpleNamespace

from django.test import TestCase

from diagnostics_engine.models.catalog import DiagnosticCategory, DiagnosticServiceMaster
from doctor_report_workspace.management.commands.profile_workspace_performance import (
    resolve_master_catalogue_service,
    seed_workspace_lines,
)


class ProfileWorkspacePerformanceSeedTests(TestCase):
    def test_resolver_prefers_lab_cbc(self):
        category = DiagnosticCategory.objects.create(code="HEM", name="Hematology")
        DiagnosticServiceMaster.objects.create(
            code="LAB-OTHER",
            name="Other Test",
            category=category,
        )
        cbc = DiagnosticServiceMaster.objects.create(
            code="LAB-CBC",
            name="Complete Blood Count",
            category=category,
        )
        self.assertEqual(resolve_master_catalogue_service().id, cbc.id)

    def test_seed_passes_existing_service_and_does_not_invent_names(self):
        category = DiagnosticCategory.objects.create(code="HEM-SEED", name="Hematology Seed")
        master = DiagnosticServiceMaster.objects.create(
            code="LAB-CBC",
            name="Complete Blood Count",
            category=category,
        )
        calls = []

        def create_order_line(**kwargs):
            calls.append(kwargs)
            return (SimpleNamespace(id=len(calls)),)

        def create_ready_report(*, line):
            return SimpleNamespace(id=line.id, report_number="R-TEST")

        def mark_line_pending_upload(*, line, minutes_ago):
            return line

        sample_report, sample_number = seed_workspace_lines(
            doctor=SimpleNamespace(id="doc"),
            clinic=SimpleNamespace(id="clinic"),
            service=master,
            seed_n=2,
            awaiting_n=1,
            create_order_line=create_order_line,
            create_ready_report=create_ready_report,
            mark_line_pending_upload=mark_line_pending_upload,
        )
        self.assertEqual(sample_number, "R-TEST")
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(call["service"].code == "LAB-CBC" for call in calls))
        self.assertTrue(all("service_name" not in call for call in calls))
        self.assertFalse(DiagnosticServiceMaster.objects.filter(name__startswith="Await ").exists())
        self.assertFalse(DiagnosticServiceMaster.objects.filter(name__startswith="Perf Panel ").exists())
        self.assertIsNotNone(sample_report)
