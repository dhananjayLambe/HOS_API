"""Super Admin lab performance parity, stage counts, permission, and non-mutation tests."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Permission
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from diagnostics_engine.models import (
    DiagnosticCategory,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticOrderTestLine,
    DiagnosticPackage,
    DiagnosticServiceMaster,
)
from diagnostics_engine.models.choices import OrderLineType, OrderStatus, ReportLifecycleStatus
from diagnostics_engine.models.reports import DiagnosticTestReport
from labs.api.services.lab_owner_metrics import evaluate
from labs.choices.tracking import DeliveryStatus
from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabOrderAssignment, LabReportDeliveryLog
from labs.tests.support.workflow_factories import home_assignment, lab_admin_client
from superadmin.services.lab_performance_admin import assignment_queryset

KOLKATA = ZoneInfo("Asia/Kolkata")
CLINICAL_KEYS = {
    "clinical_notes",
    "diagnosis",
    "structured_result",
    "report_file",
    "file_url",
    "patient_name",
    "recipient",
    "metadata",
}


def _walk_keys(payload):
    if isinstance(payload, dict):
        for key, value in payload.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(payload, list):
        for item in payload:
            yield from _walk_keys(item)


class SuperAdminLabPerformanceTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000931", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        _, _, self.branch, self.org = lab_admin_client()
        _, _, self.other_branch, self.other_org = lab_admin_client(branch_name="Other Lab Branch")
        self.assigned_at = datetime(2026, 12, 10, 9, 0, tzinfo=KOLKATA)

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _stamp(self, assignment, when=None):
        LabOrderAssignment.objects.filter(pk=assignment.pk).update(assigned_at=when or self.assigned_at)

    def _ready(self, line, status_value=ReportLifecycleStatus.READY):
        return DiagnosticTestReport.objects.create(order_test_line=line, status=status_value, revision_number=1)

    def _billable_assignment(self, branch=None, *, price="500.00", payout="460.00", fee="40.00", doctor="0.00"):
        assignment, order = home_assignment(branch or self.branch, assignment_status=LabAssignmentStatus.ACCEPTED)
        self._stamp(assignment)
        item = order.items.get()
        DiagnosticOrderItem.objects.filter(pk=item.pk).update(
            price_snapshot=Decimal(price),
            lab_payout_snapshot=Decimal(payout),
            platform_earning_snapshot=Decimal(fee),
            doctor_earning_snapshot=Decimal(doctor),
        )
        self._ready(item.test_lines.get())
        assignment.refresh_from_db()
        return assignment, order

    def _overview(self, **params):
        query = {"period": "all", **params}
        return self.client.get("/api/superadmin/lab-performance/overview/", query)

    def test_overview_matches_evaluate_for_same_assignments(self):
        self._billable_assignment()
        assignments = list(assignment_queryset({"period": "all"}))
        metrics = evaluate(assignments)
        response = self._overview()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["financials"]["business_value"], f"{metrics['business_value']:.2f}")
        self.assertEqual(response.data["financials"]["lab_payable"], f"{metrics['lab_payout']:.2f}")
        self.assertEqual(response.data["financials"]["platform_earnings"], f"{metrics['platform_fee']:.2f}")
        self.assertEqual(response.data["financials"]["orders_received"], metrics["orders_received"])
        self.assertIsNone(response.data["collected_amount"])
        self.assertIsNone(response.data["financials"]["settlement_paid"])

    def test_rejected_assignment_keeps_zero_earnings(self):
        assignment, order = home_assignment(self.branch, assignment_status=LabAssignmentStatus.REJECTED)
        self._stamp(assignment)
        item = order.items.get()
        DiagnosticOrderItem.objects.filter(pk=item.pk).update(
            price_snapshot=Decimal("300.00"),
            lab_payout_snapshot=Decimal("250.00"),
            platform_earning_snapshot=Decimal("50.00"),
        )
        self._ready(item.test_lines.get())
        response = self._overview()
        self.assertEqual(response.data["financials"]["business_value"], "0.00")
        self.assertEqual(response.data["financials"]["lab_payable"], "0.00")
        self.assertEqual(response.data["stages"]["rejected"], 1)
        self.assertEqual(response.data["stages"]["assigned"], 1)

    def test_package_is_billed_once_when_all_children_are_ready(self):
        assignment, order = home_assignment(self.branch, assignment_status=LabAssignmentStatus.ACCEPTED, with_test_lines=False)
        self._stamp(assignment)
        category = DiagnosticCategory.objects.create(name="Package Cat", code=f"C-{uuid.uuid4().hex[:6]}")
        package = DiagnosticPackage.objects.create(
            lineage_code=f"PKG-{uuid.uuid4().hex[:6]}",
            category=category,
            name="Health Panel",
        )
        service = DiagnosticServiceMaster.objects.create(code=f"svc_{uuid.uuid4().hex[:6]}", name="CBC", category=category)
        item = DiagnosticOrderItem.objects.create(
            order=order,
            line_type=OrderLineType.PACKAGE,
            diagnostic_package=package,
            name_snapshot=package.name,
            price_snapshot=Decimal("900.00"),
            lab_payout_snapshot=Decimal("700.00"),
            platform_earning_snapshot=Decimal("200.00"),
        )
        first = DiagnosticOrderTestLine.objects.create(order=order, order_item=item, service=service)
        second = DiagnosticOrderTestLine.objects.create(order=order, order_item=item, service=service)
        self._ready(first)
        response = self._overview()
        self.assertEqual(response.data["financials"]["business_value"], "0.00")
        self._ready(second)
        response = self._overview()
        self.assertEqual(response.data["financials"]["business_value"], "900.00")
        self.assertEqual(response.data["financials"]["billable_items"], 1)

    def test_cancelled_package_child_does_not_block_billing(self):
        assignment, order = home_assignment(self.branch, assignment_status=LabAssignmentStatus.ACCEPTED, with_test_lines=False)
        self._stamp(assignment)
        category = DiagnosticCategory.objects.create(name="Cancel Cat", code=f"C-{uuid.uuid4().hex[:6]}")
        package = DiagnosticPackage.objects.create(
            lineage_code=f"PKG-{uuid.uuid4().hex[:6]}",
            category=category,
            name="Cancel Panel",
        )
        service = DiagnosticServiceMaster.objects.create(code=f"svc_{uuid.uuid4().hex[:6]}", name="LFT", category=category)
        item = DiagnosticOrderItem.objects.create(
            order=order,
            line_type=OrderLineType.PACKAGE,
            diagnostic_package=package,
            name_snapshot=package.name,
            price_snapshot=Decimal("800.00"),
            lab_payout_snapshot=Decimal("600.00"),
            platform_earning_snapshot=Decimal("200.00"),
        )
        live = DiagnosticOrderTestLine.objects.create(order=order, order_item=item, service=service)
        cancelled = DiagnosticOrderTestLine.objects.create(order=order, order_item=item, service=service)
        DiagnosticOrderTestLine.objects.filter(pk=cancelled.pk).update(status="cancelled")
        self._ready(live)
        response = self._overview()
        self.assertEqual(response.data["financials"]["business_value"], "800.00")

    def test_stage_counts_stay_separate_from_financials(self):
        _, order = self._billable_assignment()
        DiagnosticOrder.objects.create(
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            encounter=order.encounter,
            consultation=order.consultation,
            patient_profile=order.patient_profile,
            doctor=order.doctor,
            status=OrderStatus.CREATED,
        )
        response = self._overview()
        self.assertEqual(response.data["stages"]["platform_orders"], 2)
        self.assertEqual(response.data["stages"]["assigned"], 1)
        self.assertEqual(response.data["financials"]["business_value"], "500.00")

    def test_whatsapp_delivery_counts_logs_not_report_lifecycle(self):
        assignment, order = self._billable_assignment()
        report = order.items.get().test_lines.get().test_reports.get()
        LabReportDeliveryLog.objects.create(
            diagnostic_test_report=report,
            delivery_channel="WHATSAPP",
            recipient="9000000001",
            delivery_status=DeliveryStatus.SENT,
            sent_at=self.assigned_at,
        )
        LabReportDeliveryLog.objects.create(
            diagnostic_test_report=report,
            delivery_channel="EMAIL",
            recipient="9000000002",
            delivery_status=DeliveryStatus.DELIVERED,
            sent_at=self.assigned_at,
        )
        response = self._overview()
        self.assertEqual(response.data["stages"]["whatsapp_logs"], 1)
        self.assertEqual(response.data["stages"]["whatsapp_sent"], 1)
        self.assertEqual(response.data["stages"]["reports_ready"], 1)
        self.assertEqual(response.data["stages"]["reports_delivered"], 0)

    def test_report_lifecycle_stays_separate_from_delivery_status(self):
        assignment, order = home_assignment(self.branch, assignment_status=LabAssignmentStatus.ACCEPTED)
        self._stamp(assignment)
        report = self._ready(order.items.get().test_lines.get(), ReportLifecycleStatus.DELIVERED)
        DiagnosticTestReport.objects.filter(pk=report.pk).update(delivery_status=DeliveryStatus.FAILED)
        response = self._overview()
        self.assertEqual(response.data["stages"]["reports_delivered"], 1)
        self.assertEqual(response.data["stages"]["whatsapp_failed"], 0)

    def test_split_mismatch_and_pending_pricing_are_exceptions(self):
        assignment, order = self._billable_assignment(price="500.00", payout="100.00", fee="40.00", doctor="0.00")
        DiagnosticOrderItem.objects.filter(order=order).update(metadata_snapshot={"pricing_pending_branch": True})
        response = self.client.get("/api/superadmin/lab-performance/exceptions/", {"period": "all", "page_size": 50})
        types = {row["type"] for row in response.data["results"]}
        self.assertIn("financial_split_mismatch", types)
        self.assertIn("missing_financial_snapshot", types)

    def test_cross_lab_aggregation_and_lab_filter(self):
        self._billable_assignment(self.branch, price="500.00", payout="460.00", fee="40.00")
        self._billable_assignment(self.other_branch, price="200.00", payout="150.00", fee="50.00")
        all_rows = self._overview()
        self.assertEqual(all_rows.data["financials"]["business_value"], "700.00")
        filtered = self._overview(lab_id=str(self.org.id))
        self.assertEqual(filtered.data["financials"]["business_value"], "500.00")
        labs = self.client.get("/api/superadmin/lab-performance/labs/", {"period": "all", "page_size": 50})
        self.assertGreaterEqual(labs.data["count"], 2)

    @override_settings(TIME_ZONE="UTC", USE_TZ=True)
    def test_month_boundary_uses_asia_kolkata(self):
        assignment, _ = self._billable_assignment()
        stamp = datetime(2026, 12, 31, 20, 0, tzinfo=ZoneInfo("UTC"))
        self._stamp(assignment, stamp)
        december = self.client.get("/api/superadmin/lab-performance/overview/", {"month": "2026-12"})
        january = self.client.get("/api/superadmin/lab-performance/overview/", {"month": "2027-01"})
        self.assertEqual(december.data["financials"]["orders_received"], 0)
        self.assertEqual(january.data["financials"]["orders_received"], 1)
        self.assertEqual(january.data["period"]["timezone"], "Asia/Kolkata")

    def test_orders_list_is_paginated_and_omits_patient_identity(self):
        self._billable_assignment()
        self._billable_assignment()
        response = self.client.get("/api/superadmin/lab-performance/orders/", {"period": "all", "page_size": 1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["page_size"], 1)
        self.assertEqual(len(response.data["results"]), 1)
        keys = set(_walk_keys(response.data))
        self.assertTrue(CLINICAL_KEYS.isdisjoint(keys), keys & CLINICAL_KEYS)

    def test_403_without_lab_performance_view(self):
        permission = Permission.objects.get(content_type__app_label="labs", codename="view_laborganization")
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)
        response = self.client.get("/api/superadmin/lab-performance/overview/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_get_only(self):
        response = self.client.post("/api/superadmin/lab-performance/overview/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_module_is_implemented(self):
        response = self.client.get("/api/superadmin/modules/lab-performance/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "implemented")

    def test_monitoring_gets_do_not_mutate_source_rows(self):
        assignment, order = self._billable_assignment()
        before = {
            "assignment": list(LabOrderAssignment.objects.order_by("id").values("id", "status", "assigned_at")),
            "orders": list(DiagnosticOrder.objects.order_by("id").values("id", "status", "updated_at")),
            "items": list(DiagnosticOrderItem.objects.order_by("id").values("id", "price_snapshot", "deleted_at")),
        }
        self.client.get("/api/superadmin/lab-performance/overview/", {"period": "all"})
        self.client.get("/api/superadmin/lab-performance/trends/", {"period": "previous_month"})
        self.client.get("/api/superadmin/lab-performance/labs/", {"period": "all"})
        self.client.get(f"/api/superadmin/lab-performance/labs/{self.org.id}/", {"period": "all"})
        self.client.get("/api/superadmin/lab-performance/financials/", {"period": "all"})
        self.client.get("/api/superadmin/lab-performance/exceptions/", {"period": "all"})
        after = {
            "assignment": list(LabOrderAssignment.objects.order_by("id").values("id", "status", "assigned_at")),
            "orders": list(DiagnosticOrder.objects.order_by("id").values("id", "status", "updated_at")),
            "items": list(DiagnosticOrderItem.objects.order_by("id").values("id", "price_snapshot", "deleted_at")),
        }
        self.assertEqual(before, after)
        self.assertEqual(assignment.status, LabAssignmentStatus.ACCEPTED)
        self.assertEqual(order.items.get().price_snapshot, Decimal("500.00"))
