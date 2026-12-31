"""Phase 1 doctor registration stores required KYC files."""

from __future__ import annotations

import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from clinic.models import Clinic
from doctor.models import GovernmentID, Registration, doctor


def _pdf(name: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b"%PDF-1.4 test document", content_type="application/pdf")


class DoctorPhase1DocumentTests(APITestCase):
    def setUp(self):
        self.url = reverse("doctor:doctor-onboarding-phase1")

    def _fields(self, username: str):
        return {
            "user": {
                "username": username,
                "first_name": "Asha",
                "last_name": "Mehta",
                "email": f"{username}@example.com",
            },
            "dob": "1990-01-15",
            "gender": "F",
            "digital_signature_consent": True,
            "terms_conditions_accepted": True,
            "data_storage_consent": True,
            "government_ids": {
                "pan_card_number": f"ABCDE{username[-4:]}F",
                "aadhar_card_number": username[-10:].zfill(12),
            },
            "registration": {
                "medical_registration_number": f"REG{username[-6:]}",
                "medical_council": "Test Council",
            },
        }

    def _multipart(self, username: str, include_files: bool = True):
        fields = self._fields(username)
        payload = {
            "user": json.dumps(fields["user"]),
            "dob": fields["dob"],
            "gender": fields["gender"],
            "digital_signature_consent": "true",
            "terms_conditions_accepted": "true",
            "data_storage_consent": "true",
            "government_ids": json.dumps(fields["government_ids"]),
            "registration": json.dumps(fields["registration"]),
        }
        if include_files:
            payload["pan_card_file"] = _pdf("pan.pdf")
            payload["aadhar_card_file"] = _pdf("aadhaar.pdf")
            payload["registration_certificate"] = _pdf("registration.pdf")
        return payload

    def test_submit_without_files_fails(self):
        response = self.client.post(self.url, self._fields("91000008801"), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(doctor.objects.filter(user__username="91000008801").exists())

        multipart_response = self.client.post(
            self.url,
            self._multipart("91000008802", include_files=False),
            format="multipart",
        )
        self.assertEqual(multipart_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(doctor.objects.filter(user__username="91000008802").exists())

    def test_submit_with_files_stores_them_on_existing_models(self):
        response = self.client.post(
            self.url,
            self._multipart("91000008803"),
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        doctor_obj = doctor.objects.get(user__username="91000008803")
        self.assertEqual(doctor_obj.account_access_status, "blocked")
        self.assertFalse(doctor_obj.user.is_active)

        government_id = GovernmentID.objects.get(doctor=doctor_obj)
        registration = Registration.objects.get(doctor=doctor_obj)
        self.assertTrue(government_id.pan_card_file)
        self.assertTrue(government_id.aadhar_card_file)
        self.assertTrue(registration.registration_certificate)
        self.assertTrue(government_id.pan_card_file.name.endswith(".pdf"))
        self.assertTrue(government_id.aadhar_card_file.name.endswith(".pdf"))
        self.assertTrue(registration.registration_certificate.name.endswith(".pdf"))

    def test_submit_with_clinic_id_persists_clinic_association(self):
        clinic = Clinic.objects.create(name="Phase1 Clinic")
        payload = self._multipart("91000008804")
        payload["clinic_id"] = str(clinic.id)
        response = self.client.post(self.url, payload, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(str(response.data["clinic_id"]), str(clinic.id))

        doctor_obj = doctor.objects.get(user__username="91000008804")
        self.assertTrue(doctor_obj.clinics.filter(id=clinic.id).exists())

        doctor_obj.user.is_active = True
        doctor_obj.user.status = True
        doctor_obj.user.save(update_fields=["is_active", "status"])
        self.client.force_authenticate(user=doctor_obj.user)
        profile = self.client.get("/api/doctor/profile/")
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        clinic_ids = {str(item["id"]) for item in profile.data["doctor_profile"]["clinic_association"]}
        self.assertIn(str(clinic.id), clinic_ids)

        extra_clinic = Clinic.objects.create(name="Added After Login")
        patch = self.client.patch(
            "/api/doctor/profile/",
            {"clinics": [str(clinic.id), str(extra_clinic.id)]},
            format="json",
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        doctor_obj.refresh_from_db()
        self.assertEqual(doctor_obj.clinics.count(), 2)

    def test_invalid_clinic_id_is_rejected(self):
        payload = self._multipart("91000008805")
        payload["clinic_id"] = "00000000-0000-0000-0000-000000000099"
        response = self.client.post(self.url, payload, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(doctor.objects.filter(user__username="91000008805").exists())
