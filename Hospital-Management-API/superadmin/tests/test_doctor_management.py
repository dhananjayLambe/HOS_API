"""Super Admin doctor list, review, approval, and login enforcement."""

from __future__ import annotations

import json

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from doctor.models import DoctorDocumentVersion, DoctorMembership, GovernmentID, KYCStatus, doctor


def _pdf(name: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b"%PDF-1.4 test document", content_type="application/pdf")


class SuperAdminDoctorManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000201", first_name="Super", last_name="Admin")
        token = str(RefreshToken.for_user(self.super_admin).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _submit_doctor(self, phone="9100007701"):
        public = APIClient()
        send = public.post("/api/doctor/onboarding/otp/send/", {"phone_number": phone}, format="json")
        verify = public.post(
            "/api/doctor/onboarding/otp/verify/",
            {"phone_number": phone, "otp": send.data.get("OTP") or cache.get(f"doctor_onboarding_otp:{phone}")},
            format="json",
        )
        payload = {
            "resume_token": verify.data["resume_token"],
            "first_name": "Ravi",
            "last_name": "Shah",
            "email": f"{phone}@example.com",
            "dob": "1988-02-02",
            "gender": "M",
            "primary_specialization": "CL",
            "address": "9 Lake Road",
            "city": "Kolhapur",
            "state": "Maharashtra",
            "pincode": "416001",
            "pan_card_number": f"PQRSX{phone[-4:]}Z",
            "aadhar_card_number": f"9999{phone[-8:]}",
            "medical_registration_number": f"REG{phone[-5:]}",
            "medical_council": "National Medical Commission",
            "education": '[{"qualification":"MBBS","institute":"City College","year_of_completion":2012}]',
            "terms_conditions_accepted": "true",
            "data_storage_consent": "true",
            "pan_card_file": _pdf("pan.pdf"),
            "aadhar_card_file": _pdf("aadhaar.pdf"),
            "registration_certificate": _pdf("reg.pdf"),
            "education_certificate_0": _pdf("edu.pdf"),
        }
        response = public.post("/api/doctor/onboarding/submit/", payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return doctor.objects.get(user__username=phone)

    def test_list_filters_and_counts(self):
        self._submit_doctor()
        response = self.client.get("/api/superadmin/doctors/", {"view": "pending", "city": "Kolhapur"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 1)
        self.assertGreaterEqual(response.data["counts"]["pending"], 1)
        self.assertIn("Kolhapur", response.data["counts"]["by_city"])
        row = response.data["results"][0]
        self.assertNotEqual(row["pan_card_number"], "PQRSX1234Z")

    def test_review_approve_and_login(self):
        doctor_obj = self._submit_doctor("9100007702")
        detail = self.client.get(f"/api/superadmin/doctors/{doctor_obj.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        document_id = detail.data["documents"]["pan"]["id"]
        preview = self.client.get(f"/api/superadmin/doctors/{doctor_obj.id}/documents/{document_id}/")
        self.assertEqual(preview.status_code, status.HTTP_200_OK)

        for item in DoctorDocumentVersion.objects.filter(doctor=doctor_obj, is_current=True):
            review = self.client.post(
                f"/api/superadmin/doctors/{doctor_obj.id}/documents/{item.id}/review/",
                {"status": "verified"},
                format="json",
            )
            self.assertEqual(review.status_code, status.HTTP_200_OK)

        approve = self.client.post(f"/api/superadmin/doctors/{doctor_obj.id}/approve/", {}, format="json")
        self.assertEqual(approve.status_code, status.HTTP_200_OK)
        doctor_obj.refresh_from_db()
        doctor_obj.user.refresh_from_db()
        self.assertEqual(doctor_obj.application_status, "approved")
        self.assertEqual(doctor_obj.account_access_status, "active")
        self.assertTrue(doctor_obj.user.is_active)

        public = APIClient()
        send = public.post("/api/auth/send-otp/", {"phone_number": "9100007702", "role": "doctor"}, format="json")
        self.assertEqual(send.status_code, status.HTTP_200_OK)

    def test_reject_correction_and_delete(self):
        doctor_obj = self._submit_doctor("9100007703")
        correction = self.client.post(
            f"/api/superadmin/doctors/{doctor_obj.id}/correction/",
            {"note": "Upload a clearer PAN"},
            format="json",
        )
        self.assertEqual(correction.status_code, status.HTTP_200_OK)
        reject = self.client.post(
            f"/api/superadmin/doctors/{doctor_obj.id}/reject/",
            {"reason": "Incomplete identity evidence"},
            format="json",
        )
        self.assertEqual(reject.status_code, status.HTTP_200_OK)
        delete = self.client.delete(f"/api/superadmin/doctors/{doctor_obj.id}/")
        self.assertEqual(delete.status_code, status.HTTP_200_OK)
        self.assertFalse(doctor.objects.filter(id=doctor_obj.id).exists())
        self.assertFalse(User.objects.filter(username="9100007703").exists())

    def test_approve_errors_reject_reason_deactivate_and_legacy_documents(self):
        doctor_obj = self._submit_doctor("9100007704")
        incomplete = self.client.post(f"/api/superadmin/doctors/{doctor_obj.id}/approve/", {}, format="json")
        self.assertEqual(incomplete.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(incomplete.data["error"], "Verify every current document before approval.")

        missing_reason = self.client.post(f"/api/superadmin/doctors/{doctor_obj.id}/reject/", {}, format="json")
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing_reason.data["error"], "Rejection reason is required.")

        DoctorDocumentVersion.objects.filter(doctor=doctor_obj).delete()
        detail = self.client.get(f"/api/superadmin/doctors/{doctor_obj.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        kinds = {item["kind"] for item in detail.data["legacy_documents"]}
        self.assertIn("pan", kinds)
        self.assertIn("aadhaar", kinds)
        self.assertIn("registration", kinds)
        preview = self.client.get(f"/api/superadmin/doctors/{doctor_obj.id}/legacy-documents/pan/")
        self.assertEqual(preview.status_code, status.HTTP_200_OK)

        doctor_obj.application_status = "approved"
        doctor_obj.account_access_status = "active"
        doctor_obj.save(update_fields=["application_status", "account_access_status"])
        doctor_obj.user.is_active = True
        doctor_obj.user.save(update_fields=["is_active"])

        already = self.client.post(f"/api/superadmin/doctors/{doctor_obj.id}/approve/", {}, format="json")
        self.assertEqual(already.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(already.data["error"], "Already approved.")

        blocked_delete = self.client.delete(f"/api/superadmin/doctors/{doctor_obj.id}/")
        self.assertEqual(blocked_delete.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Remove the doctor from the platform", blocked_delete.data["error"])

        deactivate = self.client.post(f"/api/superadmin/doctors/{doctor_obj.id}/deactivate/", {}, format="json")
        self.assertEqual(deactivate.status_code, status.HTTP_200_OK)
        doctor_obj.refresh_from_db()
        doctor_obj.user.refresh_from_db()
        self.assertEqual(doctor_obj.account_access_status, "deactivated")
        self.assertFalse(doctor_obj.user.is_active)

        public = APIClient()
        send = public.post("/api/auth/send-otp/", {"phone_number": "9100007704", "role": "doctor"}, format="json")
        self.assertEqual(send.status_code, status.HTTP_403_FORBIDDEN)

        pending = self._submit_doctor("9100007705")
        delete = self.client.delete(f"/api/superadmin/doctors/{pending.id}/")
        self.assertEqual(delete.status_code, status.HTTP_200_OK)
        self.assertFalse(doctor.objects.filter(id=pending.id).exists())

    def test_uploaded_documents_include_legacy_photo_signature_and_membership(self):
        doctor_obj = self._submit_doctor("9100007706")
        DoctorDocumentVersion.objects.filter(doctor=doctor_obj).delete()
        doctor_obj.photo.save("photo.png", SimpleUploadedFile("photo.png", b"png-bytes", content_type="image/png"), save=True)
        kyc, _ = KYCStatus.objects.get_or_create(doctor=doctor_obj)
        kyc.digital_signature.save(
            "signature.png",
            SimpleUploadedFile("signature.png", b"png-bytes", content_type="image/png"),
            save=True,
        )
        membership = DoctorMembership.objects.create(doctor=doctor_obj, organization_name="IMA")
        membership.certificate.save("ima.pdf", _pdf("ima.pdf"), save=True)

        detail = self.client.get(f"/api/superadmin/doctors/{doctor_obj.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        labels = {item["label"] for item in detail.data["uploaded_documents"]}
        self.assertIn("PAN card", labels)
        self.assertIn("Profile photo", labels)
        self.assertIn("Digital signature", labels)
        self.assertIn("Membership certificate: IMA", labels)
        checklist = {item["label"]: item["uploaded"] for item in detail.data["document_checklist"]}
        self.assertTrue(checklist["PAN card"])
        self.assertTrue(checklist["Profile photo"])
        self.assertTrue(checklist["Digital signature"])

        listing = self.client.get("/api/superadmin/doctors/", {"view": "pending", "search": "9100007706"})
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        listed = listing.data["results"][0]["uploaded_documents"]
        self.assertTrue(any(item["kind"] == "photo" for item in listed))

        preview = self.client.get(
            f"/api/superadmin/doctors/{doctor_obj.id}/membership-documents/{membership.id}/"
        )
        self.assertEqual(preview.status_code, status.HTTP_200_OK)

    def _submit_phase1_doctor(self, phone="9100007710"):
        public = APIClient()
        payload = {
            "user": json.dumps(
                {
                    "username": phone,
                    "first_name": "Fds",
                    "last_name": "Fsda",
                    "email": f"{phone}@example.com",
                }
            ),
            "dob": "1990-01-15",
            "gender": "M",
            "digital_signature_consent": "true",
            "terms_conditions_accepted": "true",
            "data_storage_consent": "true",
            "government_ids": json.dumps(
                {
                    "pan_card_number": f"ABCDE{phone[-4:]}F",
                    "aadhar_card_number": phone[-10:].zfill(12),
                }
            ),
            "registration": json.dumps(
                {
                    "medical_registration_number": f"REG{phone[-6:]}",
                    "medical_council": "National Medical Commission",
                }
            ),
            "pan_card_file": _pdf("pan.pdf"),
            "aadhar_card_file": _pdf("aadhaar.pdf"),
            "registration_certificate": _pdf("registration.pdf"),
        }
        response = public.post("/api/doctor/onboarding/phase1/", payload, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return doctor.objects.get(user__username=phone)

    def test_phase1_registration_files_can_be_approved_without_post_login_docs(self):
        doctor_obj = self._submit_phase1_doctor("9100007711")
        detail = self.client.get(f"/api/superadmin/doctors/{doctor_obj.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertTrue(detail.data["completeness"]["documents_complete"])
        checklist = {item["label"]: item["uploaded"] for item in detail.data["document_checklist"]}
        self.assertTrue(checklist["PAN card"])
        self.assertTrue(checklist["Aadhaar card"])
        self.assertTrue(checklist["Medical registration certificate"])
        self.assertFalse(checklist["Education certificate"])
        self.assertFalse(checklist["Profile photo"])
        self.assertFalse(checklist["Digital signature"])

        approve = self.client.post(f"/api/superadmin/doctors/{doctor_obj.id}/approve/", {}, format="json")
        self.assertEqual(approve.status_code, status.HTTP_200_OK)
        doctor_obj.refresh_from_db()
        doctor_obj.user.refresh_from_db()
        self.assertEqual(doctor_obj.application_status, "approved")
        self.assertEqual(doctor_obj.account_access_status, "active")
        self.assertTrue(doctor_obj.user.is_active)

        missing = self._submit_phase1_doctor("9100007712")
        GovernmentID.objects.filter(doctor=missing).update(pan_card_file=None)
        blocked = self.client.post(f"/api/superadmin/doctors/{missing.id}/approve/", {}, format="json")
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(blocked.data["error"], "Mandatory documents are incomplete.")

        kyc = KYCStatus.objects.get(doctor=doctor_obj)
        self.assertTrue(kyc.kya_verified)
        self.assertEqual(kyc.pan_status, "approved")
        self.assertEqual(kyc.aadhar_status, "approved")
        self.assertEqual(kyc.registration_status, "approved")
        self.assertEqual(kyc.education_status, "pending")
        self.assertEqual(kyc.photo_status, "pending")

        doctor_client = APIClient()
        doctor_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(doctor_obj.user).access_token}"
        )
        kyc_status = doctor_client.get("/api/doctor/kyc/status/")
        self.assertEqual(kyc_status.status_code, status.HTTP_200_OK)
        detailed = kyc_status.data["data"]["detailed_status"]
        self.assertEqual(detailed["pan"]["status"], "approved")
        self.assertEqual(detailed["aadhar"]["status"], "approved")
        self.assertEqual(detailed["registration"]["status"], "approved")
        self.assertEqual(detailed["education"]["status"], "pending")
        self.assertEqual(detailed["photo"]["status"], "pending")

    def test_already_approved_doctor_kyc_status_falls_back_without_kyc_row(self):
        doctor_obj = self._submit_phase1_doctor("9100007713")
        KYCStatus.objects.filter(doctor=doctor_obj).delete()
        doctor_obj.application_status = "approved"
        doctor_obj.account_access_status = "active"
        doctor_obj.kyc_verified = True
        doctor_obj.kyc_overall_status = "verified"
        doctor_obj.save(
            update_fields=[
                "application_status",
                "account_access_status",
                "kyc_verified",
                "kyc_overall_status",
            ]
        )
        doctor_obj.user.is_active = True
        doctor_obj.user.status = True
        doctor_obj.user.save(update_fields=["is_active", "status"])

        doctor_client = APIClient()
        doctor_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(doctor_obj.user).access_token}"
        )
        kyc_status = doctor_client.get("/api/doctor/kyc/status/")
        self.assertEqual(kyc_status.status_code, status.HTTP_200_OK)
        detailed = kyc_status.data["data"]["detailed_status"]
        self.assertEqual(detailed["pan"]["status"], "approved")
        self.assertEqual(detailed["aadhar"]["status"], "approved")
        self.assertEqual(detailed["registration"]["status"], "approved")
        self.assertEqual(detailed["education"]["status"], "pending")
