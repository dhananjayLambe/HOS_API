"""Preferred date/slot writes for pending and accepted lab order assignments."""

from __future__ import annotations

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabCollectionRequest, LabVisitAppointment
from labs.tests.support.workflow_factories import (
    confirm_patient_payment,
    home_assignment,
    lab_admin_client,
    lab_mode_assignment,
)


class LabOrderBookingSlotAPITests(TestCase):
    def setUp(self):
        self.client, self.lab_user, self.branch, _org = lab_admin_client()
        self.tomorrow = timezone.localdate() + timedelta(days=1)

    def _detail_url(self, assignment_id):
        return reverse("lab-order-assignment-detail", kwargs={"assignment_id": assignment_id})

    def _patch_url(self, assignment_id):
        return reverse("lab-order-booking-slot", kwargs={"assignment_id": assignment_id})

    def _accept_url(self, assignment_id):
        return reverse("lab-order-accept", kwargs={"assignment_id": assignment_id})

    def _payload(self, slot="10 AM - 12 PM"):
        return {"preferred_date": self.tomorrow.isoformat(), "preferred_slot": slot}

    def test_pending_detail_without_slot_is_blank(self):
        assignment, _order = home_assignment(self.branch)
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(body["preferred_slot_label"], "—")
        self.assertIsNone(body["preferred_date"])
        self.assertIsNone(body["preferred_slot"])

    def test_pending_patch_saves_booking_slot(self):
        assignment, order = home_assignment(self.branch)
        res = self.client.patch(self._patch_url(assignment.id), self._payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(body["preferred_date"], self.tomorrow.isoformat())
        self.assertEqual(body["preferred_slot"], "10 AM - 12 PM")
        self.assertIn("10 AM - 12 PM", body["preferred_slot_label"])
        order.refresh_from_db()
        self.assertEqual(
            order.operational_metadata["booking_slot"],
            {"preferred_date": self.tomorrow.isoformat(), "preferred_slot": "10 AM - 12 PM"},
        )
        self.assertFalse(LabCollectionRequest.objects.filter(diagnostic_order=order).exists())

    def test_home_accept_copies_saved_booking_slot(self):
        assignment, order = home_assignment(self.branch)
        save = self.client.patch(self._patch_url(assignment.id), self._payload("4 PM - 6 PM"), format="json")
        self.assertEqual(save.status_code, status.HTTP_200_OK)
        confirm_patient_payment(assignment)
        accept = self.client.post(self._accept_url(assignment.id))
        self.assertEqual(accept.status_code, status.HTTP_200_OK)
        collection = LabCollectionRequest.objects.get(diagnostic_order=order)
        self.assertEqual(collection.preferred_date, self.tomorrow)
        self.assertEqual(collection.preferred_slot, "4 PM - 6 PM")

    def test_accepted_home_patch_updates_preferred_not_confirmed(self):
        assignment, order = home_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.ACCEPTED,
        )
        collection = LabCollectionRequest.objects.create(
            diagnostic_order=order,
            lab_branch=self.branch,
            preferred_date=timezone.localdate(),
            preferred_slot="Flexible",
            confirmed_date=timezone.localdate(),
            confirmed_slot="8 AM - 10 AM",
            collection_type="HOME",
        )
        res = self.client.patch(self._patch_url(assignment.id), self._payload("2 PM - 4 PM"), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        collection.refresh_from_db()
        self.assertEqual(collection.preferred_date, self.tomorrow)
        self.assertEqual(collection.preferred_slot, "2 PM - 4 PM")
        self.assertEqual(collection.confirmed_slot, "8 AM - 10 AM")

    def test_visit_accept_copies_saved_booking_slot(self):
        assignment, order = lab_mode_assignment(self.branch)
        save = self.client.patch(self._patch_url(assignment.id), self._payload("12 PM - 2 PM"), format="json")
        self.assertEqual(save.status_code, status.HTTP_200_OK)
        confirm_patient_payment(assignment)
        accept = self.client.post(self._accept_url(assignment.id))
        self.assertEqual(accept.status_code, status.HTTP_200_OK)
        visit = LabVisitAppointment.objects.get(diagnostic_order=order)
        self.assertEqual(visit.appointment_date, self.tomorrow)
        self.assertEqual(visit.appointment_slot, "12 PM - 2 PM")

    def test_accepted_visit_patch_updates_appointment_slot(self):
        assignment, order = lab_mode_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.ACCEPTED,
        )
        visit = LabVisitAppointment.objects.create(
            diagnostic_order=order,
            lab_branch=self.branch,
            appointment_date=timezone.localdate(),
            appointment_slot="Flexible",
        )
        res = self.client.patch(self._patch_url(assignment.id), self._payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        visit.refresh_from_db()
        self.assertEqual(visit.appointment_date, self.tomorrow)
        self.assertEqual(visit.appointment_slot, "10 AM - 12 PM")

    def test_patch_rejected_when_assignment_is_rejected(self):
        assignment, _order = home_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.REJECTED,
        )
        res = self.client.patch(self._patch_url(assignment.id), self._payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)

    def test_patch_rejects_past_date_and_unknown_slot(self):
        assignment, _order = home_assignment(self.branch)
        past = self.client.patch(
            self._patch_url(assignment.id),
            {"preferred_date": (timezone.localdate() - timedelta(days=1)).isoformat(), "preferred_slot": "Flexible"},
            format="json",
        )
        self.assertEqual(past.status_code, status.HTTP_400_BAD_REQUEST)
        unknown = self.client.patch(
            self._patch_url(assignment.id),
            {"preferred_date": self.tomorrow.isoformat(), "preferred_slot": "Anytime"},
            format="json",
        )
        self.assertEqual(unknown.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pending_patch_updates_existing_slot(self):
        assignment, order = home_assignment(self.branch)
        first = self.client.patch(self._patch_url(assignment.id), self._payload("8 AM - 10 AM"), format="json")
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        second = self.client.patch(self._patch_url(assignment.id), self._payload("4 PM - 6 PM"), format="json")
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(second.json()["preferred_slot"], "4 PM - 6 PM")
        order.refresh_from_db()
        self.assertEqual(order.operational_metadata["booking_slot"]["preferred_slot"], "4 PM - 6 PM")

    def test_pending_delete_clears_booking_slot(self):
        assignment, order = home_assignment(self.branch)
        save = self.client.patch(self._patch_url(assignment.id), self._payload(), format="json")
        self.assertEqual(save.status_code, status.HTTP_200_OK)
        res = self.client.delete(self._patch_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(body["preferred_slot_label"], "—")
        self.assertIsNone(body["preferred_date"])
        self.assertIsNone(body["preferred_slot"])
        order.refresh_from_db()
        self.assertNotIn("booking_slot", order.operational_metadata or {})

    def test_accepted_home_delete_clears_preferred_slot(self):
        assignment, order = home_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.ACCEPTED,
        )
        collection = LabCollectionRequest.objects.create(
            diagnostic_order=order,
            lab_branch=self.branch,
            preferred_date=self.tomorrow,
            preferred_slot="10 AM - 12 PM",
            confirmed_date=timezone.localdate(),
            confirmed_slot="8 AM - 10 AM",
            collection_type="HOME",
        )
        order.operational_metadata = {
            "booking_slot": {
                "preferred_date": self.tomorrow.isoformat(),
                "preferred_slot": "10 AM - 12 PM",
            }
        }
        order.save(update_fields=["operational_metadata"])
        res = self.client.delete(self._patch_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        collection.refresh_from_db()
        self.assertEqual(collection.preferred_slot, "")
        self.assertEqual(collection.confirmed_slot, "8 AM - 10 AM")
        self.assertIsNone(res.json()["preferred_slot"])

    def test_delete_rejected_when_assignment_is_rejected(self):
        assignment, _order = home_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.REJECTED,
        )
        res = self.client.delete(self._patch_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
