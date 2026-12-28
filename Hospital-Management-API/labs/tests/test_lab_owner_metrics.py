"""Monthly Revenue: lab payout from billable snapshots, month and branch scope."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.urls import reverse
from rest_framework import status

from diagnostics_engine.models import DiagnosticOrderItem
from diagnostics_engine.models.choices import OrderStatus, ReportLifecycleStatus
from diagnostics_engine.models.reports import DiagnosticTestReport
from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabOrderAssignment
from labs.tests.support.workflow_factories import home_assignment, lab_admin_client, other_branch

KOLKATA = ZoneInfo("Asia/Kolkata")


class MonthlyRevenueAPITests(TestCase):
    def setUp(self):
        self.client, self.lab_user, self.branch, self.org = lab_admin_client()
        self.month = "2026-12"
        self.assigned_at = datetime(2026, 12, 10, 9, 0, tzinfo=KOLKATA)

    def _summary(self, **params):
        return self.client.get(reverse("lab-owner-dashboard-summary"), {"month": self.month, **params})

    def _stamp(self, assignment):
        LabOrderAssignment.objects.filter(pk=assignment.pk).update(assigned_at=self.assigned_at)

    def _ready(self, line):
        DiagnosticTestReport.objects.create(order_test_line=line, status=ReportLifecycleStatus.READY, revision_number=1)

    def test_ready_test_counts_lab_payout_once(self):
        assignment, order = home_assignment(self.branch, assignment_status=LabAssignmentStatus.ACCEPTED)
        self._stamp(assignment)
        order.status = OrderStatus.COMPLETED
        order.save(update_fields=["status"])
        item = order.items.get()
        DiagnosticOrderItem.objects.filter(pk=item.pk).update(
            price_snapshot=Decimal("500.00"),
            platform_earning_snapshot=Decimal("40.00"),
            lab_payout_snapshot=Decimal("460.00"),
        )
        self._ready(item.test_lines.get())

        body = self._summary().json()
        self.assertEqual(body["lab_payout"], "460.00")
        self.assertEqual(body["business_value"], "500.00")
        self.assertEqual(body["platform_fee"], "40.00")
        self.assertEqual(body["tests_booked"], 1)
        self.assertEqual(body["tests_completed"], 1)
        self.assertIsNone(body["collected_amount"])
        self.assertEqual(body["top_tests_by_payout"][0]["lab_payout"], "460.00")

        detail = self.client.get(reverse("lab-owner-dashboard-business"), {"month": self.month, "group": "test"})
        self.assertEqual(detail.json()["lab_payout"], body["lab_payout"])

    def test_rejected_order_lists_the_test_with_zero_earnings(self):
        assignment, order = home_assignment(self.branch, assignment_status=LabAssignmentStatus.REJECTED)
        self._stamp(assignment)
        item = order.items.get()
        DiagnosticOrderItem.objects.filter(pk=item.pk).update(lab_payout_snapshot=Decimal("300.00"))
        self._ready(item.test_lines.get())

        body = self._summary().json()
        self.assertEqual(body["lab_payout"], "0.00")
        self.assertEqual(body["tests_rejected"], 1)
        self.assertEqual(body["tests_booked"], 1)
        self.assertEqual(body["orders_rejected"], 1)

    def test_other_organization_branch_is_rejected(self):
        _client, _user, _branch, other_org = lab_admin_client(branch_name="Other Org")
        outsider = other_branch(other_org)
        response = self._summary(branch_id=str(outsider.id))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
