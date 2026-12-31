import uuid
from io import BytesIO

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from account.models import User
from doctor.models import KYCStatus
from doctor.models import doctor as DoctorModel


def _png_bytes(*, mode="RGB", size=(240, 80), color=(0, 0, 0)):
    buffer = BytesIO()
    Image.new(mode, size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def _jpeg_bytes():
    buffer = BytesIO()
    Image.new("RGB", (120, 40), (0, 0, 0)).save(buffer, format="JPEG")
    return buffer.getvalue()


class DigitalSignatureUploadTests(APITestCase):
    def setUp(self):
        group, _ = Group.objects.get_or_create(name="doctor")
        self.user = User.objects.create_user(
            username=f"doc_sig_{uuid.uuid4().hex[:10]}",
            password="testpass123",
            first_name="Asha",
            last_name="Mehta",
        )
        self.user.groups.add(group)
        self.doctor = DoctorModel.objects.create(user=self.user, primary_specialization="General")
        self.client.force_authenticate(user=self.user)
        self.url = reverse("doctor:upload-digital-signature")

    def _upload(self, uploaded):
        return self.client.patch(self.url, {"digital_signature": uploaded}, format="multipart")

    def test_valid_png_upload_succeeds_and_uses_doctor_signatures_path(self):
        uploaded = SimpleUploadedFile("signature.png", _png_bytes(), content_type="image/png")
        response = self._upload(uploaded)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        kyc_status = KYCStatus.objects.get(doctor=self.doctor)
        self.assertTrue(kyc_status.digital_signature)
        doctor_uuid = str(self.doctor.id).replace("-", "")
        self.assertTrue(kyc_status.digital_signature.name.startswith(f"doctor_signatures/{doctor_uuid}/"))
        self.assertTrue(kyc_status.digital_signature.name.endswith(".png"))
        max_length = KYCStatus._meta.get_field("digital_signature").max_length
        self.assertLessEqual(len(kyc_status.digital_signature.name), max_length)
        with kyc_status.digital_signature.open("rb") as stored:
            self.assertTrue(stored.read().startswith(b"\x89PNG"))

        status_response = self.client.get(reverse("doctor:doctor-kyc-status"))
        self.assertEqual(status_response.status_code, status.HTTP_200_OK)
        signature_url = status_response.data["data"]["digital_signature"]
        self.assertTrue(signature_url)
        self.assertIn("doctor_signatures/", signature_url)

    def test_upload_creates_kyc_status_when_missing(self):
        self.assertFalse(KYCStatus.objects.filter(doctor=self.doctor).exists())
        uploaded = SimpleUploadedFile("signature.png", _png_bytes(), content_type="image/png")
        response = self._upload(uploaded)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        kyc_status = KYCStatus.objects.get(doctor=self.doctor)
        self.assertTrue(kyc_status.digital_signature)
        self.assertTrue(response.data["data"]["digital_signature"])

    def test_jpeg_svg_and_pdf_uploads_are_rejected(self):
        cases = [
            SimpleUploadedFile("signature.jpg", _jpeg_bytes(), content_type="image/jpeg"),
            SimpleUploadedFile("signature.svg", b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", content_type="image/svg+xml"),
            SimpleUploadedFile("signature.pdf", b"%PDF-1.4 fake", content_type="application/pdf"),
        ]
        for uploaded in cases:
            response = self._upload(uploaded)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, uploaded.name)

    def test_png_over_2mb_is_rejected(self):
        uploaded = SimpleUploadedFile(
            "signature.png",
            _png_bytes() + (b"0" * (2 * 1024 * 1024)),
            content_type="image/png",
        )
        response = self._upload(uploaded)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_corrupted_png_is_rejected(self):
        uploaded = SimpleUploadedFile(
            "signature.png",
            b"\x89PNG\r\n\x1a\nnot-a-real-png",
            content_type="image/png",
        )
        response = self._upload(uploaded)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_white_background_png_is_accepted(self):
        uploaded = SimpleUploadedFile(
            "signature.png",
            _png_bytes(mode="RGB", color=(255, 255, 255)),
            content_type="image/png",
        )
        response = self._upload(uploaded)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_transparent_png_is_accepted(self):
        uploaded = SimpleUploadedFile(
            "signature.png",
            _png_bytes(mode="RGBA", color=(0, 0, 0, 0)),
            content_type="image/png",
        )
        response = self._upload(uploaded)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
