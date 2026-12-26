"""Phase 1 doctor onboarding consent records."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from account.models import User
from doctor.consent_policies import CONSENT_SOURCE, POLICY_VERSION, policy_text_hash
from doctor.models import DoctorPolicyConsent, doctor


class DoctorPhase1ConsentTests(APITestCase):
    def setUp(self):
        self.url = reverse("doctor:doctor-onboarding-phase1")

    def _payload(self, username: str, **overrides):
        data = {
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
        data.update(overrides)
        return data

    def test_all_three_accepted_creates_consent_records(self):
        before = timezone.now()
        response = self.client.post(self.url, self._payload("91000009901"), format="json")
        after = timezone.now()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["terms_conditions_accepted"])
        self.assertTrue(response.data["data_storage_consent"])
        self.assertTrue(response.data["digital_signature_consent"])

        doctor_obj = doctor.objects.get(user__username="91000009901")
        records = list(DoctorPolicyConsent.objects.filter(doctor=doctor_obj).order_by("consent_type"))
        self.assertEqual(len(records), 3)
        self.assertEqual(
            {record.consent_type for record in records},
            {"terms", "data_processing", "digital_signature"},
        )
        for record in records:
            self.assertTrue(record.accepted)
            self.assertEqual(record.policy_version, POLICY_VERSION)
            self.assertEqual(record.source, CONSENT_SOURCE)
            self.assertEqual(record.user_id, doctor_obj.user_id)
            self.assertEqual(record.policy_text_hash, policy_text_hash(record.consent_type))
            self.assertGreaterEqual(record.accepted_at, before - timedelta(seconds=1))
            self.assertLessEqual(record.accepted_at, after + timedelta(seconds=1))

    def test_false_or_missing_values_create_records_only_for_accepted_flags(self):
        response = self.client.post(
            self.url,
            self._payload(
                "91000009902",
                terms_conditions_accepted=False,
                data_storage_consent=True,
                digital_signature_consent=False,
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        doctor_obj = doctor.objects.get(user__username="91000009902")
        records = list(DoctorPolicyConsent.objects.filter(doctor=doctor_obj))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].consent_type, "data_processing")
        self.assertEqual(records[0].policy_version, POLICY_VERSION)

        missing_response = self.client.post(
            self.url,
            {
                "user": {
                    "username": "91000009903",
                    "first_name": "Ravi",
                    "last_name": "Shah",
                    "email": "91000009903@example.com",
                },
                "dob": "1988-04-02",
                "gender": "M",
                "government_ids": {
                    "pan_card_number": "ABCDE9903F",
                    "aadhar_card_number": "910000099003",
                },
                "registration": {
                    "medical_registration_number": "REG09903",
                    "medical_council": "Test Council",
                },
            },
            format="json",
        )
        self.assertEqual(missing_response.status_code, status.HTTP_201_CREATED)
        missing_doctor = doctor.objects.get(user__username="91000009903")
        self.assertFalse(missing_doctor.terms_and_conditions_acceptance)
        self.assertFalse(missing_doctor.consent_for_data_storage)
        self.assertFalse(missing_doctor.digital_signature_consent)
        self.assertEqual(DoctorPolicyConsent.objects.filter(doctor=missing_doctor).count(), 0)

    def test_consent_record_failure_rolls_back_registration(self):
        with patch(
            "doctor.consent.DoctorPolicyConsent.objects.create",
            side_effect=RuntimeError("consent write failed"),
        ):
            response = self.client.post(self.url, self._payload("91000009904"), format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username="91000009904").exists())
        self.assertFalse(doctor.objects.filter(user__username="91000009904").exists())
        self.assertEqual(DoctorPolicyConsent.objects.count(), 0)
