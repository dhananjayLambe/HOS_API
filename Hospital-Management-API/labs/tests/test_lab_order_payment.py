"""Payment display, patient confirmation, and Accept gating for lab orders."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from rest_framework import status

from diagnostics_engine.models import DiagnosticCategory, DiagnosticOrderItem, DiagnosticPackage
from diagnostics_engine.models.choices import OrderLineType
from labs.choices.workflow import LabAssignmentStatus
from labs.tests.support.workflow_factories import (
    confirm_patient_payment,
    home_assignment,
    lab_admin_client,
    lab_mode_assignment,
)


class LabOrderPaymentAPITests(TestCase):
    def setUp(self):
        self.client, self.lab_user, self.branch, _org = lab_admin_client()

    def _detail_url(self, assignment_id):
        return reverse("lab-order-assignment-detail", kwargs={"assignment_id": assignment_id})

    def _booking_url(self, assignment_id):
        return reverse("lab-order-booking", kwargs={"assignment_id": assignment_id})

    def _accept_url(self, assignment_id):
        return reverse("lab-order-accept", kwargs={"assignment_id": assignment_id})

    def test_detail_sums_two_line_snapshots_for_payment(self):
        assignment, order = lab_mode_assignment(self.branch)
        first = order.items.get()
        first.price_snapshot = Decimal("600.00")
        first.name_snapshot = "Test A"
        first.save(update_fields=["price_snapshot", "name_snapshot", "updated_at"])
        DiagnosticOrderItem.objects.create(
            order=order,
            line_type=OrderLineType.TEST,
            service=first.service,
            name_snapshot="Test B",
            price_snapshot=Decimal("400.00"),
            metadata_snapshot={},
        )
        order.discount_amount = Decimal("0.00")
        order.final_amount = Decimal("1000.00")
        order.save(update_fields=["discount_amount", "final_amount", "updated_at"])

        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payment = res.json()["payment"]
        self.assertEqual(len(payment["lines"]), 2)
        self.assertEqual(
            payment["lines"][0],
            {
                "name": "Test A",
                "selling_price": "600.00",
                "collected_amount": "600.00",
                "mrp": "690.00",
                "discount_amount": "90.00",
            },
        )
        self.assertEqual(
            payment["lines"][1],
            {
                "name": "Test B",
                "selling_price": "400.00",
                "collected_amount": "400.00",
                "mrp": "460.00",
                "discount_amount": "60.00",
            },
        )
        self.assertEqual(payment["collected_amount"], "1000.00")
        self.assertEqual(payment["mrp"], "1150.00")
        self.assertEqual(payment["discount_amount"], "150.00")
        self.assertFalse(res.json()["patient_agreed_to_booking"])
        order.refresh_from_db()
        self.assertEqual(order.discount_amount, Decimal("0.00"))

    def test_package_line_uses_package_snapshot_not_expanded_tests(self):
        assignment, order = lab_mode_assignment(self.branch, with_test_lines=False)
        cat = DiagnosticCategory.objects.create(
            name=f"PkgCat {uuid.uuid4().hex[:6]}",
            code=f"PC-{uuid.uuid4().hex[:6]}",
        )
        package = DiagnosticPackage.objects.create(
            lineage_code=f"PKG-{uuid.uuid4().hex[:6]}",
            category=cat,
            name="Health Package",
        )
        DiagnosticOrderItem.objects.create(
            order=order,
            line_type=OrderLineType.PACKAGE,
            diagnostic_package=package,
            name_snapshot="Health Package",
            price_snapshot=Decimal("800.00"),
            metadata_snapshot={},
        )
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payment = res.json()["payment"]
        self.assertEqual(
            payment["lines"],
            [
                {
                    "name": "Health Package",
                    "selling_price": "800.00",
                    "collected_amount": "800.00",
                    "mrp": "920.00",
                    "discount_amount": "120.00",
                }
            ],
        )
        self.assertEqual(payment["collected_amount"], "800.00")
        self.assertEqual(payment["mrp"], "920.00")
        self.assertEqual(payment["discount_amount"], "120.00")

    def test_pending_patch_records_patient_confirmation(self):
        assignment, order = lab_mode_assignment(self.branch)
        res = self.client.patch(
            self._booking_url(assignment.id),
            {
                "patient_agreed_to_booking": True,
                "collected_amount": "1.00",
                "mrp": "1.00",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertTrue(body["patient_agreed_to_booking"])
        self.assertEqual(body["patient_agreed_amount"], body["payment"]["collected_amount"])
        order.refresh_from_db()
        self.assertTrue(order.patient_agreed_to_booking)
        self.assertEqual(order.patient_agreed_amount, Decimal(body["payment"]["collected_amount"]))
        self.assertEqual(order.discount_amount, Decimal("0.00"))

    def test_accept_blocked_without_confirmation(self):
        assignment, _order = home_assignment(self.branch)
        res = self.client.post(self._accept_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("confirmation", res.json()["detail"].lower())
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, LabAssignmentStatus.PENDING)

    def test_accept_allowed_after_confirmation(self):
        assignment, _order = lab_mode_assignment(self.branch)
        confirm_patient_payment(assignment)
        res = self.client.post(self._accept_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, LabAssignmentStatus.ACCEPTED)

    def test_confirmation_rejected_when_not_pending(self):
        assignment, _order = lab_mode_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.ACCEPTED,
        )
        res = self.client.patch(
            self._booking_url(assignment.id),
            {"patient_agreed_to_booking": True},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
