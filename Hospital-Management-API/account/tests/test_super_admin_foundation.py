"""Super Admin account creation, admin-session handoff, and existing staff OTP roles."""

from __future__ import annotations

import uuid

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from account.api.views import _get_otp
from account.models import User
from account.services.super_admin_service import SuperAdminAccountError, ensure_super_admin
from labs.choices.auth import LabType, LabUserRole, RegistrationStatus
from labs.models import LabBranch, LabOrganization, LabUser


class SuperAdminAccountCommandTests(TestCase):
    def test_ensure_super_admin_creates_staff_account_with_groups_and_permissions(self):
        user, created = ensure_super_admin(
            phone="9000000001",
            first_name="Super",
            last_name="Admin",
        )

        self.assertTrue(created)
        self.assertEqual(user.username, "9000000001")
        self.assertTrue(user.is_active)
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.groups.filter(name="superadmin").exists())
        self.assertTrue(user.groups.filter(name="admin").exists())
        self.assertFalse(user.groups.filter(name="doctor").exists())
        self.assertGreater(user.user_permissions.count(), 0)

    def test_ensure_super_admin_is_idempotent_for_the_same_phone(self):
        first, created_first = ensure_super_admin(
            phone="9000000002",
            first_name="Super",
            last_name="Admin",
        )
        second, created_second = ensure_super_admin(
            phone="9000000002",
            first_name="Updated",
            last_name="Admin",
        )

        self.assertTrue(created_first)
        self.assertFalse(created_second)
        self.assertEqual(first.id, second.id)
        self.assertEqual(second.first_name, "Updated")
        self.assertEqual(User.objects.filter(username="9000000002").count(), 1)

    def test_ensure_super_admin_refuses_existing_doctor_lab_and_helpdesk_phones(self):
        for phone, group_name in (
            ("9000000011", "doctor"),
            ("9000000012", "labadmin"),
            ("9000000013", "helpdesk"),
        ):
            user = User.objects.create_user(
                username=phone,
                password="testpass123",
                first_name="Existing",
                last_name="User",
            )
            group, _ = Group.objects.get_or_create(name=group_name)
            user.groups.add(group)
            with self.assertRaises(SuperAdminAccountError):
                ensure_super_admin(phone=phone, first_name="Super", last_name="Admin")

    def test_command_refuses_existing_doctor_phone(self):
        user = User.objects.create_user(
            username="9000000014",
            password="testpass123",
            first_name="Doc",
            last_name="Tor",
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        user.groups.add(group)

        with self.assertRaises(CommandError):
            call_command(
                "ensure_super_admin",
                phone="9000000014",
                first_name="Super",
                last_name="Admin",
            )


class AdminSessionBridgeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = "/api/auth/admin-session/"

    def _user(self, phone: str, group_name: str, *, is_staff: bool = False, is_active: bool = True) -> User:
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name="Test",
            last_name="User",
            is_active=is_active,
            is_staff=is_staff,
        )
        group, _ = Group.objects.get_or_create(name=group_name)
        user.groups.add(group)
        return user

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_super_admin_jwt_creates_django_admin_session(self):
        user, _ = ensure_super_admin(
            phone="9000000021",
            first_name="Super",
            last_name="Admin",
        )
        self._auth(user)

        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data.get("admin_path"), "/admin/")
        admin_response = self.client.get("/admin/")
        self.assertEqual(admin_response.status_code, 200)

    def test_admin_session_rejects_doctor_labadmin_helpdesk_inactive_and_non_staff(self):
        cases = (
            self._user("9000000031", "doctor"),
            self._user("9000000032", "labadmin"),
            self._user("9000000033", "helpdesk"),
            self._user("9000000034", "superadmin", is_staff=True, is_active=False),
            self._user("9000000035", "superadmin", is_staff=False, is_active=True),
        )
        for user in cases:
            self._auth(user)
            response = self.client.post(self.url, {}, format="json")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, user.username)

    def test_admin_session_requires_jwt(self):
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ExistingStaffOtpLoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.send_url = "/api/auth/send-otp/"
        self.verify_url = "/api/auth/verify-otp/"

    def _staff_user(self, phone: str, group_name: str) -> User:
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

    def _lab_user(self, phone: str) -> User:
        user = self._staff_user(phone, "labadmin")
        org = LabOrganization.objects.create(
            organization_name="OTP Lab",
            display_name="OTP Lab",
            organization_code=f"ORG{uuid.uuid4().hex[:6]}",
            slug=f"otp-lab-{uuid.uuid4().hex[:8]}",
            lab_type=LabType.PATHOLOGY_LAB,
            owner_name="OTP Owner",
            primary_contact_number=phone,
            registration_status=RegistrationStatus.APPROVED,
        )
        branch = LabBranch.objects.create(
            organization=org,
            branch_name="Main",
            branch_code=f"BR{uuid.uuid4().hex[:8]}",
        )
        LabUser.objects.create(
            user=user,
            organization=org,
            branch=branch,
            role=LabUserRole.ADMIN,
            is_primary_admin=True,
        )
        return user

    def _assert_otp_login(self, phone: str, role: str) -> None:
        send = self.client.post(
            self.send_url,
            {"phone_number": phone, "role": role},
            format="json",
        )
        self.assertEqual(send.status_code, status.HTTP_200_OK, send.data)
        otp = send.data.get("OTP") or _get_otp(role, phone)
        self.assertTrue(otp)

        verify = self.client.post(
            self.verify_url,
            {"phone_number": phone, "role": role, "otp": otp},
            format="json",
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK, verify.data)
        self.assertEqual(verify.data.get("status"), "login_success")
        self.assertEqual(verify.data.get("role"), role)
        self.assertIn("access", verify.data.get("tokens", {}))

        session = self.client.post(
            "/api/auth/admin-session/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {verify.data['tokens']['access']}",
        )
        self.assertEqual(session.status_code, status.HTTP_403_FORBIDDEN)

    def test_doctor_otp_login_still_works_and_cannot_open_admin_session(self):
        self._staff_user("9000000041", "doctor")
        self._assert_otp_login("9000000041", "doctor")

    def test_helpdesk_otp_login_still_works_and_cannot_open_admin_session(self):
        self._staff_user("9000000042", "helpdesk")
        self._assert_otp_login("9000000042", "helpdesk")

    def test_labadmin_otp_login_still_works_and_cannot_open_admin_session(self):
        self._lab_user("9000000043")
        self._assert_otp_login("9000000043", "labadmin")

    def test_super_admin_otp_login_still_uses_shared_staff_otp(self):
        ensure_super_admin(phone="9000000044", first_name="Super", last_name="Admin")
        send = self.client.post(
            self.send_url,
            {"phone_number": "9000000044", "role": "superadmin"},
            format="json",
        )
        self.assertEqual(send.status_code, status.HTTP_200_OK, send.data)
        otp = send.data.get("OTP") or _get_otp("superadmin", "9000000044")
        self.assertTrue(otp)
        verify = self.client.post(
            self.verify_url,
            {"phone_number": "9000000044", "role": "superadmin", "otp": otp},
            format="json",
        )
        self.assertEqual(verify.status_code, status.HTTP_200_OK, verify.data)
        self.assertEqual(verify.data.get("role"), "superadmin")
