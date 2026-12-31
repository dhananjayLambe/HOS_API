"""Super Admin clinic list, approval, access, and login enforcement."""

from __future__ import annotations

from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from clinic.models import Clinic, ClinicAddress, ClinicAdminProfile

try:
    from business_audit.models import BusinessAudit
except Exception:  # pragma: no cover
    BusinessAudit = None


class SuperAdminClinicManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000301", first_name="Super", last_name="Admin")
        token = str(RefreshToken.for_user(self.super_admin).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _clinic(self, name="City Clinic", city="Pune", pincode="411001", **kwargs):
        clinic = Clinic.objects.create(
            name=name,
            contact_number_primary="9876543210",
            email_address=f"{name.replace(' ', '').lower()}@example.com",
            registration_number=kwargs.pop("registration_number", f"REG-{name.replace(' ', '')}-{Clinic.objects.count()}"),
            **kwargs,
        )
        ClinicAddress.objects.create(
            clinic=clinic,
            address="12 Clinic Road",
            city=city,
            state="Maharashtra",
            pincode=pincode,
        )
        return clinic

    def _admin(self, clinic, phone="9811100301", kya_verified=False, kya_completed=False):
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name="Clinic",
            last_name="Admin",
            email=f"{phone}@example.com",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name="clinic_admin")
        user.groups.add(group)
        ClinicAdminProfile.objects.create(
            user=user,
            clinic=clinic,
            kya_completed=kya_completed or kya_verified,
            kya_verified=kya_verified,
        )
        return user

    def _staff(self, phone, group_name):
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name="Staff",
            last_name="User",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name=group_name)
        user.groups.add(group)
        return user

    def test_list_search_filters_and_pagination(self):
        pending = self._clinic("Alpha Clinic", city="Pune", pincode="411001")
        approved = self._clinic("Beta Clinic", city="Mumbai", pincode="400001")
        approved.status = "approved"
        approved.is_approved = True
        approved.access_status = "active"
        approved.save(update_fields=["status", "is_approved", "access_status"])

        listing = self.client.get("/api/superadmin/clinics/", {"search": "Alpha", "city": "Pune", "pincode": "411001"})
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(listing.data["results"][0]["id"], str(pending.id))
        self.assertIn("counts", listing.data)

        pending_view = self.client.get("/api/superadmin/clinics/", {"view": "pending"})
        self.assertGreaterEqual(pending_view.data["counts"]["pending"], 1)
        approved_view = self.client.get("/api/superadmin/clinics/", {"status": "approved", "access_status": "active"})
        self.assertEqual(approved_view.data["results"][0]["id"], str(approved.id))

        page = self.client.get("/api/superadmin/clinics/", {"page": 1, "page_size": 1})
        self.assertEqual(page.status_code, status.HTTP_200_OK)
        self.assertEqual(page.data["page_size"], 1)
        self.assertEqual(len(page.data["results"]), 1)

    def test_detail_missing_clinic_and_incomplete_admin(self):
        clinic = self._clinic("Detail Clinic")
        detail = self.client.get(f"/api/superadmin/clinics/{clinic.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIsNone(detail.data["admin"])
        self.assertEqual(detail.data["address"]["city"], "Pune")

        missing = self.client.get("/api/superadmin/clinics/00000000-0000-0000-0000-000000000001/")
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(missing.data["error"], "Clinic not found.")

        incomplete = self._clinic("Incomplete Admin Clinic")
        self._admin(incomplete, phone="9811100302", kya_verified=False)
        incomplete_detail = self.client.get(f"/api/superadmin/clinics/{incomplete.id}/")
        self.assertEqual(incomplete_detail.status_code, status.HTTP_200_OK)
        self.assertFalse(incomplete_detail.data["admin"]["kya_verified"])

    def test_approve_reject_and_invalid_transitions(self):
        clinic = self._clinic("Approve Clinic")
        self._admin(clinic, phone="9811100303", kya_verified=False)

        approve = self.client.post(f"/api/superadmin/clinics/{clinic.id}/approve/", {}, format="json")
        self.assertEqual(approve.status_code, status.HTTP_200_OK)
        clinic.refresh_from_db()
        self.assertEqual(clinic.status, "approved")
        self.assertTrue(clinic.is_approved)
        self.assertTrue(clinic.kyc_completed)
        self.assertTrue(clinic.kyc_verified)
        self.assertFalse(clinic.is_featured)
        self.assertEqual(clinic.access_status, "inactive")
        self.assertEqual(clinic.reviewed_by_id, self.super_admin.id)
        self.assertIsNotNone(clinic.reviewed_at)
        profile = clinic.admin_profile
        self.assertFalse(profile.kya_verified)

        again = self.client.post(f"/api/superadmin/clinics/{clinic.id}/approve/", {}, format="json")
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

        reject_approved = self.client.post(
            f"/api/superadmin/clinics/{clinic.id}/reject/",
            {"reason": "Too late"},
            format="json",
        )
        self.assertEqual(reject_approved.status_code, status.HTTP_400_BAD_REQUEST)

        pending = self._clinic("Reject Clinic")
        missing_reason = self.client.post(f"/api/superadmin/clinics/{pending.id}/reject/", {}, format="json")
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(missing_reason.data["error"], "Rejection reason is required.")

        reject = self.client.post(
            f"/api/superadmin/clinics/{pending.id}/reject/",
            {"reason": "Incomplete registration"},
            format="json",
        )
        self.assertEqual(reject.status_code, status.HTTP_200_OK)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "rejected")
        self.assertEqual(pending.rejection_reason, "Incomplete registration")
        self.assertEqual(pending.access_status, "inactive")

        approve_rejected = self.client.post(f"/api/superadmin/clinics/{pending.id}/approve/", {}, format="json")
        self.assertEqual(approve_rejected.status_code, status.HTTP_400_BAD_REQUEST)

    def test_activate_deactivate_and_login_gate(self):
        clinic = self._clinic("Access Clinic")
        admin = self._admin(clinic, phone="9811100304", kya_verified=True)

        activate_pending = self.client.post(f"/api/superadmin/clinics/{clinic.id}/activate/", {}, format="json")
        self.assertEqual(activate_pending.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.post(f"/api/superadmin/clinics/{clinic.id}/approve/", {}, format="json")
        activate = self.client.post(f"/api/superadmin/clinics/{clinic.id}/activate/", {}, format="json")
        self.assertEqual(activate.status_code, status.HTTP_200_OK)
        clinic.refresh_from_db()
        admin.refresh_from_db()
        self.assertEqual(clinic.access_status, "active")
        self.assertTrue(admin.is_active)

        login = APIClient().post(
            "/api/clinic/clinic-admin/login/",
            {"username": "9811100304", "password": "testpass123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)

        missing_reason = self.client.post(f"/api/superadmin/clinics/{clinic.id}/deactivate/", {}, format="json")
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)

        deactivate = self.client.post(
            f"/api/superadmin/clinics/{clinic.id}/deactivate/",
            {"reason": "Compliance hold"},
            format="json",
        )
        self.assertEqual(deactivate.status_code, status.HTTP_200_OK)
        clinic.refresh_from_db()
        admin.refresh_from_db()
        self.assertEqual(clinic.status, "approved")
        self.assertTrue(clinic.is_approved)
        self.assertEqual(clinic.access_status, "inactive")
        self.assertEqual(clinic.access_reason, "Compliance hold")
        self.assertFalse(admin.is_active)

        blocked = APIClient().post(
            "/api/clinic/clinic-admin/login/",
            {"username": "9811100304", "password": "testpass123"},
            format="json",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)

        reactivate = self.client.post(f"/api/superadmin/clinics/{clinic.id}/activate/", {}, format="json")
        self.assertEqual(reactivate.status_code, status.HTTP_200_OK)
        already_active = self.client.post(f"/api/superadmin/clinics/{clinic.id}/activate/", {}, format="json")
        self.assertEqual(already_active.status_code, status.HTTP_400_BAD_REQUEST)

    def test_kya_incomplete_activation_does_not_enable_login(self):
        clinic = self._clinic("KYA Clinic")
        admin = self._admin(clinic, phone="9811100305", kya_verified=False)
        self.client.post(f"/api/superadmin/clinics/{clinic.id}/approve/", {}, format="json")
        activate = self.client.post(f"/api/superadmin/clinics/{clinic.id}/activate/", {}, format="json")
        self.assertEqual(activate.status_code, status.HTTP_200_OK)
        admin.refresh_from_db()
        clinic.refresh_from_db()
        self.assertEqual(clinic.access_status, "active")
        login = APIClient().post(
            "/api/clinic/clinic-admin/login/",
            {"username": "9811100305", "password": "testpass123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthorized_roles_cannot_access_clinic_apis(self):
        clinic = self._clinic("Secure Clinic")
        for phone, group_name in (
            ("9000000302", "doctor"),
            ("9000000303", "clinic_admin"),
            ("9000000304", "labadmin"),
        ):
            other = APIClient()
            user = self._staff(phone, group_name)
            other.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
            response = other.get("/api/superadmin/clinics/")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, group_name)
            action = other.post(f"/api/superadmin/clinics/{clinic.id}/approve/", {}, format="json")
            self.assertEqual(action.status_code, status.HTTP_403_FORBIDDEN, group_name)

    def test_audit_events_are_recorded(self):
        if BusinessAudit is None:
            self.skipTest("BusinessAudit is unavailable")
        clinic = self._clinic("Audit Clinic")
        self.client.post(f"/api/superadmin/clinics/{clinic.id}/approve/", {}, format="json")
        self.client.post(f"/api/superadmin/clinics/{clinic.id}/activate/", {}, format="json")
        events = set(
            BusinessAudit.objects.filter(resource_id=str(clinic.id)).values_list("event", flat=True)
        )
        self.assertIn("clinic.approved", events)
        self.assertIn("clinic.activated", events)

    def test_operational_backfill_shape_allows_verified_admin_login(self):
        clinic = self._clinic("Legacy Clinic")
        clinic.status = "approved"
        clinic.is_approved = True
        clinic.access_status = "active"
        clinic.save(update_fields=["status", "is_approved", "access_status"])
        self._admin(clinic, phone="9811100306", kya_verified=True)
        login = APIClient().post(
            "/api/clinic/clinic-admin/login/",
            {"username": "9811100306", "password": "testpass123"},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)
