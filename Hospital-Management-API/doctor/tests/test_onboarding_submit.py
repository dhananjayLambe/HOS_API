"""Doctor onboarding OTP, mandatory documents, and login block."""

from __future__ import annotations

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from doctor.models import doctor


def _pdf(name: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b"%PDF-1.4 test document", content_type="application/pdf")


class DoctorOnboardingSubmitTests(APITestCase):
    def _verify(self, phone: str) -> str:
        send = self.client.post("/api/doctor/onboarding/otp/send/", {"phone_number": phone}, format="json")
        self.assertEqual(send.status_code, status.HTTP_200_OK)
        otp = send.data.get("OTP") or cache.get(f"doctor_onboarding_otp:{phone}")
        verify = self.client.post(
            "/api/doctor/onboarding/otp/verify/",
            {"phone_number": phone, "otp": otp},
            format="json",
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK)
        return verify.data["resume_token"]

    def _payload(self, token: str, phone: str) -> dict:
        return {
            "resume_token": token,
            "first_name": "Asha",
            "last_name": "Mehta",
            "email": f"{phone}@example.com",
            "dob": "1990-01-15",
            "gender": "F",
            "primary_specialization": "GEN",
            "address": "12 Clinic Road",
            "city": "Pune",
            "state": "Maharashtra",
            "pincode": "411001",
            "pan_card_number": "ABCDE1234F",
            "aadhar_card_number": "123456789012",
            "medical_registration_number": "REG90001",
            "medical_council": "National Medical Commission",
            "education": '[{"qualification":"MBBS","institute":"Test College","year_of_completion":2014}]',
            "terms_conditions_accepted": "true",
            "data_storage_consent": "true",
            "digital_signature_consent": "true",
            "pan_card_file": _pdf("pan.pdf"),
            "aadhar_card_file": _pdf("aadhaar.pdf"),
            "registration_certificate": _pdf("reg.pdf"),
            "education_certificate_0": _pdf("edu.pdf"),
        }

    def test_submit_requires_documents_and_blocks_login(self):
        token = self._verify("9100008801")
        incomplete = self._payload(token, "9100008801")
        incomplete.pop("pan_card_file")
        response = self.client.post("/api/doctor/onboarding/submit/", incomplete)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        token = self._verify("9100008801")
        response = self.client.post("/api/doctor/onboarding/submit/", self._payload(token, "9100008801"))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["application_status"], "submitted")
        self.assertEqual(response.data["data"]["account_access_status"], "blocked")
        doctor_obj = doctor.objects.get(user__username="9100008801")
        self.assertFalse(doctor_obj.user.is_active)
        self.assertTrue(doctor_obj.public_id)

        otp = self.client.post(
            "/api/auth/send-otp/",
            {"phone_number": "9100008801", "role": "doctor"},
            format="json",
        )
        self.assertEqual(otp.status_code, status.HTTP_403_FORBIDDEN)

    def test_specialties_come_from_master(self):
        response = self.client.get("/api/doctor/onboarding/specialties/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        codes = {item["code"] for item in response.data["data"]}
        self.assertIn("GEN", codes)
