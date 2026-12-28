"""Assignment detail addresses and PATCH booking-address for pending lab orders."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse
from rest_framework import status

from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabCollectionRequest
from labs.services.collection_request_provisioning import build_address_snapshot_from_order
from labs.tests.support.workflow_factories import (
    confirm_patient_payment,
    home_assignment,
    lab_admin_client,
    lab_mode_assignment,
)
from patient_account.models import PatientAddress


class LabOrderBookingAddressAPITests(TestCase):
    def setUp(self):
        self.client, self.lab_user, self.branch, _org = lab_admin_client()

    def _detail_url(self, assignment_id):
        return reverse("lab-order-assignment-detail", kwargs={"assignment_id": assignment_id})

    def _patch_url(self, assignment_id):
        return reverse("lab-order-booking-address", kwargs={"assignment_id": assignment_id})

    def _delete_url(self, assignment_id, patient_address_id):
        return reverse(
            "lab-order-booking-address-delete",
            kwargs={"assignment_id": assignment_id, "patient_address_id": patient_address_id},
        )

    def _accept_url(self, assignment_id):
        return reverse("lab-order-accept", kwargs={"assignment_id": assignment_id})

    def test_detail_without_address_returns_empty_booking(self):
        assignment, _order = home_assignment(self.branch)
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(body["patient_addresses"], [])
        self.assertIsNone(body["booking_address"])
        self.assertEqual(body["patient_address"], "")
        self.assertIn("address_defaults", body)

    def test_detail_address_defaults_from_clinic(self):
        from clinic.models import ClinicAddress

        assignment, order = home_assignment(self.branch)
        clinic = order.consultation.encounter.clinic
        ClinicAddress.objects.create(
            clinic=clinic,
            address="Clinic Street",
            city="kolhapur",
            state="Maharashtra",
            pincode="416002",
            country="India",
        )
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        defaults = res.json()["address_defaults"]
        self.assertEqual(defaults["source"], "clinic")
        self.assertEqual(defaults["city"], "kolhapur")
        self.assertEqual(defaults["state"], "Maharashtra")
        self.assertEqual(defaults["pincode"], "416002")
        self.assertNotIn("street", defaults)

    def test_detail_address_defaults_fall_back_when_clinic_is_na(self):
        from clinic.models import ClinicAddress
        from labs.models import BranchServiceArea, LabAddress

        assignment, order = home_assignment(self.branch)
        clinic = order.consultation.encounter.clinic
        ClinicAddress.objects.create(
            clinic=clinic,
            address="NA",
            city="NA",
            state="NA",
            pincode="NA",
        )
        LabAddress.objects.update_or_create(
            branch=self.branch,
            defaults={
                "address_line_1": "Lab Road",
                "city": "kolhapur",
                "state": "Maharashtra",
                "pincode": "416002",
            },
        )
        BranchServiceArea.objects.create(
            branch=self.branch,
            pincode="416002",
            city="kolhapur",
            state="Maharashtra",
            is_home_collection_available=True,
            is_active=True,
        )
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        defaults = res.json()["address_defaults"]
        self.assertEqual(defaults["source"], "lab")
        self.assertEqual(defaults["city"], "kolhapur")
        self.assertEqual(defaults["state"], "Maharashtra")
        self.assertEqual(defaults["pincode"], "416002")

    def test_detail_includes_saved_address_and_type(self):
        assignment, order = home_assignment(self.branch)
        address = PatientAddress.objects.create(
            account=order.patient_profile.account,
            address_type=PatientAddress.WORK,
            street="12 MG Road",
            city="Pune",
            state="MH",
            country="India",
            pincode="411001",
        )
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(len(body["patient_addresses"]), 1)
        self.assertEqual(body["patient_addresses"][0]["id"], str(address.id))
        self.assertEqual(body["patient_addresses"][0]["address_type"], "work")
        self.assertEqual(body["booking_address"]["address_type"], "work")
        self.assertIn("12 MG Road", body["patient_address"])
        self.assertEqual(body["booking_address"]["address_type"], "work")

    def test_visit_order_detail_also_returns_addresses(self):
        assignment, order = lab_mode_assignment(self.branch)
        PatientAddress.objects.create(
            account=order.patient_profile.account,
            address_type=PatientAddress.HOME,
            street="Visit Street",
            city="Pune",
            pincode="411002",
        )
        res = self.client.get(self._detail_url(assignment.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(body["collection_type"], "VISIT")
        self.assertEqual(len(body["patient_addresses"]), 1)
        self.assertIn("Visit Street", body["patient_address"])

    def test_patch_assignment_detail_creates_home_address(self):
        assignment, order = home_assignment(self.branch)
        res = self.client.patch(
            self._detail_url(assignment.id),
            {"street": "Detail Street", "city": "Pune", "pincode": "411010"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["booking_address"]["address_line_1"], "Detail Street")
        self.assertEqual(res.json()["booking_address"]["address_type"], "home")
        self.assertTrue(
            PatientAddress.objects.filter(
                account=order.patient_profile.account,
                street="Detail Street",
            ).exists()
        )

    def test_patch_creates_home_address_by_default(self):
        assignment, order = home_assignment(self.branch)
        res = self.client.patch(
            self._patch_url(assignment.id),
            {"street": "45 FC Road", "city": "Pune", "pincode": "411004"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        body = res.json()
        self.assertEqual(body["booking_address"]["address_type"], "home")
        self.assertEqual(body["booking_address"]["address_line_1"], "45 FC Road")
        address = PatientAddress.objects.get(account=order.patient_profile.account)
        self.assertEqual(address.address_type, PatientAddress.HOME)
        order.refresh_from_db()
        snapshot = order.operational_metadata["booking_address"]
        self.assertEqual(snapshot["patient_address_id"], str(address.id))
        self.assertEqual(snapshot["address_type"], "home")

    def test_patch_can_save_work_and_other_types(self):
        assignment, order = home_assignment(self.branch)
        res = self.client.patch(
            self._patch_url(assignment.id),
            {
                "address_type": "work",
                "street": "Office 9",
                "city": "Pune",
                "pincode": "411005",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["booking_address"]["address_type"], "work")
        address = PatientAddress.objects.get(account=order.patient_profile.account)
        self.assertEqual(address.address_type, PatientAddress.WORK)

        res = self.client.patch(
            self._patch_url(assignment.id),
            {
                "patient_address_id": str(address.id),
                "address_type": "other",
                "street": "Other Lane",
                "city": "Pune",
                "pincode": "411006",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        address.refresh_from_db()
        self.assertEqual(address.address_type, PatientAddress.OTHER)
        self.assertEqual(address.street, "Other Lane")

    def test_patch_selects_existing_saved_address(self):
        assignment, order = home_assignment(self.branch)
        home = PatientAddress.objects.create(
            account=order.patient_profile.account,
            address_type=PatientAddress.HOME,
            street="Home Street",
            city="Pune",
            pincode="411001",
        )
        work = PatientAddress.objects.create(
            account=order.patient_profile.account,
            address_type=PatientAddress.WORK,
            street="Work Street",
            city="Pune",
            pincode="411007",
        )
        res = self.client.patch(
            self._patch_url(assignment.id),
            {"patient_address_id": str(work.id)},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["booking_address"]["patient_address_id"], str(work.id))
        home.refresh_from_db()
        self.assertEqual(home.street, "Home Street")

    def test_patch_rejected_when_assignment_not_pending(self):
        assignment, _order = home_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.ACCEPTED,
        )
        res = self.client.patch(
            self._patch_url(assignment.id),
            {"street": "Late Street", "city": "Pune", "pincode": "411001"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)

    def test_home_accept_copies_booking_snapshot(self):
        assignment, order = home_assignment(self.branch)
        patch = self.client.patch(
            self._patch_url(assignment.id),
            {
                "address_type": "home",
                "street": "Collect Here",
                "city": "Pune",
                "pincode": "411008",
                "landmark": "Near park",
            },
            format="json",
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        expected = build_address_snapshot_from_order(order)
        self.assertEqual(expected["address_line_1"], "Collect Here")
        self.assertEqual(expected["landmark"], "Near park")

        confirm_patient_payment(assignment)
        accept = self.client.post(self._accept_url(assignment.id))
        self.assertEqual(accept.status_code, status.HTTP_200_OK)
        collection = LabCollectionRequest.objects.get(diagnostic_order=order)
        self.assertEqual(collection.address_snapshot["address_line_1"], "Collect Here")
        self.assertEqual(collection.address_snapshot["pincode"], "411008")
        self.assertEqual(collection.address_snapshot["address_type"], "home")

    def test_delete_selected_address_clears_booking_snapshot(self):
        assignment, order = home_assignment(self.branch)
        patch = self.client.patch(
            self._patch_url(assignment.id),
            {"street": "Mistake Lane", "city": "Pune", "pincode": "411001"},
            format="json",
        )
        address_id = patch.json()["booking_address"]["patient_address_id"]
        res = self.client.delete(self._delete_url(assignment.id, address_id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["patient_addresses"], [])
        self.assertIsNone(res.json()["booking_address"])
        self.assertFalse(PatientAddress.objects.filter(pk=address_id).exists())
        order.refresh_from_db()
        self.assertNotIn("booking_address", order.operational_metadata or {})

    def test_delete_other_saved_address_keeps_booking_snapshot(self):
        assignment, order = home_assignment(self.branch)
        home = PatientAddress.objects.create(
            account=order.patient_profile.account,
            address_type=PatientAddress.HOME,
            street="Home Street",
            city="Pune",
            pincode="411001",
        )
        work = PatientAddress.objects.create(
            account=order.patient_profile.account,
            address_type=PatientAddress.WORK,
            street="Work Street",
            city="Pune",
            pincode="411007",
        )
        self.client.patch(
            self._patch_url(assignment.id),
            {"patient_address_id": str(home.id)},
            format="json",
        )
        res = self.client.delete(self._delete_url(assignment.id, work.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["booking_address"]["patient_address_id"], str(home.id))
        self.assertFalse(PatientAddress.objects.filter(pk=work.id).exists())
        self.assertTrue(PatientAddress.objects.filter(pk=home.id).exists())

    def test_delete_rejected_when_assignment_not_pending(self):
        assignment, order = home_assignment(
            self.branch,
            assignment_status=LabAssignmentStatus.ACCEPTED,
        )
        address = PatientAddress.objects.create(
            account=order.patient_profile.account,
            street="Keep Street",
            city="Pune",
            pincode="411001",
        )
        res = self.client.delete(self._delete_url(assignment.id, address.id))
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(PatientAddress.objects.filter(pk=address.id).exists())

    def test_delete_other_patient_address_returns_404(self):
        assignment, _order = home_assignment(self.branch)
        _other_assignment, other_order = home_assignment(self.branch)
        foreign = PatientAddress.objects.create(
            account=other_order.patient_profile.account,
            street="Other Patient",
            city="Pune",
            pincode="411001",
        )
        res = self.client.delete(self._delete_url(assignment.id, foreign.id))
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(PatientAddress.objects.filter(pk=foreign.id).exists())
