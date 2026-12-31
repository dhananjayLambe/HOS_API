"""Super Admin dashboard session, navigation, overview, and module permissions."""

from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin


class SuperAdminDashboardApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(
            phone="9000000101",
            first_name="Super",
            last_name="Admin",
        )

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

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

    def test_me_returns_permissions_and_landing_path_for_super_admin(self):
        self._auth(self.super_admin)
        response = self.client.get("/api/superadmin/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["role"], "superadmin")
        self.assertEqual(response.data["landing_path"], "/super-admin-dashboard/")
        self.assertIn("doctor.view", response.data["permissions"])
        self.assertIn("overview.view", response.data["permissions"])

    def test_me_rejects_doctor_helpdesk_labadmin_and_anonymous(self):
        for phone, group_name in (
            ("9000000102", "doctor"),
            ("9000000103", "helpdesk"),
            ("9000000104", "labadmin"),
        ):
            self._auth(self._staff_user(phone, group_name))
            response = self.client.get("/api/superadmin/me/")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, group_name)

        self.client.credentials()
        response = self.client.get("/api/superadmin/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_navigation_hides_doctor_when_view_permission_is_missing(self):
        permission = Permission.objects.get(
            content_type__app_label="doctor",
            codename="view_doctor",
        )
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)

        me = self.client.get("/api/superadmin/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertNotIn("doctor.view", me.data["permissions"])

        navigation = self.client.get("/api/superadmin/navigation/")
        self.assertEqual(navigation.status_code, status.HTTP_200_OK)
        hrefs = [
            item["href"]
            for group in navigation.data["groups"]
            for item in group["items"]
        ]
        self.assertNotIn("/super-admin-dashboard/doctors/", hrefs)
        self.assertIn("/super-admin-dashboard/", hrefs)

    def test_module_api_returns_403_without_doctor_view(self):
        permission = Permission.objects.get(
            content_type__app_label="doctor",
            codename="view_doctor",
        )
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)

        response = self.client.get("/api/superadmin/modules/doctors/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_module_api_returns_not_implemented_when_permitted(self):
        self._auth(self.super_admin)
        response = self.client.get("/api/superadmin/modules/doctors/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "implemented")

        clinics = self.client.get("/api/superadmin/modules/clinics/")
        self.assertEqual(clinics.status_code, status.HTTP_200_OK)
        self.assertEqual(clinics.data["status"], "implemented")

        labs = self.client.get("/api/superadmin/modules/labs/")
        self.assertEqual(labs.status_code, status.HTTP_200_OK)
        self.assertEqual(labs.data["status"], "implemented")

        patients = self.client.get("/api/superadmin/modules/patients/")
        self.assertEqual(patients.status_code, status.HTTP_200_OK)
        self.assertEqual(patients.data["status"], "implemented")

        orders = self.client.get("/api/superadmin/modules/orders/")
        self.assertEqual(orders.status_code, status.HTTP_200_OK)
        self.assertEqual(orders.data["status"], "implemented")

        collections = self.client.get("/api/superadmin/modules/collections/")
        self.assertEqual(collections.status_code, status.HTTP_200_OK)
        self.assertEqual(collections.data["status"], "implemented")

        reports = self.client.get("/api/superadmin/modules/reports/")
        self.assertEqual(reports.status_code, status.HTTP_200_OK)
        self.assertEqual(reports.data["status"], "implemented")

        doctor_performance = self.client.get("/api/superadmin/modules/doctor-performance/")
        self.assertEqual(doctor_performance.status_code, status.HTTP_200_OK)
        self.assertEqual(doctor_performance.data["status"], "implemented")

        lab_performance = self.client.get("/api/superadmin/modules/lab-performance/")
        self.assertEqual(lab_performance.status_code, status.HTTP_200_OK)
        self.assertEqual(lab_performance.data["status"], "implemented")

    def test_overview_returns_null_placeholders_without_fake_zeroes(self):
        self._auth(self.super_admin)
        response = self.client.get("/api/superadmin/overview/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        metrics = {item["key"]: item for item in response.data["metrics"]}
        self.assertEqual(metrics["total_doctors"]["status"], "connected")
        self.assertIsInstance(metrics["total_doctors"]["value"], int)
        self.assertEqual(len(response.data["queues"]), 9)
        self.assertEqual(len(response.data["lifecycle"]), 8)
        connected_keys = {
            "total_doctors",
            "doctor_approvals",
            "doctor_kyc",
            "clinic_approvals",
            "total_labs",
            "lab_approvals",
            "lab_documents",
            "total_patients",
            "diagnostic_orders",
            "orders_awaiting_lab",
            "collections",
            "reports",
        }
        for section in ("metrics", "queues", "performance", "revenue"):
            for item in response.data[section]:
                if item["key"] in connected_keys:
                    self.assertEqual(item["status"], "connected")
                    self.assertIsInstance(item["value"], int)
                    continue
                self.assertIsNone(item["value"])
                self.assertEqual(item["status"], "not_connected")
                self.assertNotEqual(item["value"], 0)

    def test_admin_session_still_opens_django_admin(self):
        self._auth(self.super_admin)
        response = self.client.post("/api/auth/admin-session/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data.get("admin_path"), "/admin/")
