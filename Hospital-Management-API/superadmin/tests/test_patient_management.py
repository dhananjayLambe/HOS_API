"""Super Admin patient growth dashboard and registration attribution."""

from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from clinic.models import Clinic, ClinicAddress
from doctor.models import doctor as Doctor
from helpdesk.models import HelpdeskClinicUser
from patient_account.models import PatientAccount, PatientAddress, PatientProfile


CLINICAL_KEYS = {
    "medical_history",
    "allergies",
    "prescriptions",
    "reports",
    "encounters",
    "blood_group",
    "health_metrics",
    "chronic_conditions",
}


class SuperAdminPatientManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000501", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        self.clinic_a = self._clinic("Sunrise Clinic", "Pune", "411001")
        self.clinic_b = self._clinic("Lake Clinic", "Mumbai", "400001")

        self.doctor_user = self._user("9000000502", "Asha", "Rao", "doctor")
        self.doctor = Doctor.objects.create(user=self.doctor_user, primary_specialization="Cardiology")
        self.doctor.clinics.add(self.clinic_a)

        self.multi_doctor_user = self._user("9000000503", "Vikram", "Shah", "doctor")
        self.multi_doctor = Doctor.objects.create(user=self.multi_doctor_user, primary_specialization="General")
        self.multi_doctor.clinics.add(self.clinic_a, self.clinic_b)

        self.helpdesk_user = self._user("9000000504", "Help", "Desk", "helpdesk")
        HelpdeskClinicUser.objects.create(user=self.helpdesk_user, clinic=self.clinic_a, is_active=True)
        self._phone = 9000000600

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _user(self, phone, first_name, last_name, group_name=None):
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name=first_name,
            last_name=last_name,
            is_active=True,
        )
        if group_name:
            group, _ = Group.objects.get_or_create(name=group_name)
            user.groups.add(group)
        return user

    def _clinic(self, name, city, pincode):
        clinic = Clinic.objects.create(
            name=name,
            contact_number_primary="9876543210",
            email_address=f"{name.replace(' ', '').lower()}@example.com",
            registration_number=f"REG-{name.replace(' ', '')}-{Clinic.objects.count()}",
        )
        ClinicAddress.objects.create(clinic=clinic, city=city, pincode=pincode, state="Maharashtra")
        return clinic

    def _next_phone(self):
        self._phone += 1
        return str(self._phone)

    def _account(self, *, created_by=None, source="self", city=None, pincode=None, active=True, user=None):
        user = user or self._user(self._next_phone(), "Pat", "Client", "patient")
        account = PatientAccount.objects.create(
            user=user,
            created_by=created_by,
            onboarding_source=source,
            is_active=active,
        )
        PatientProfile.objects.create(
            account=account,
            first_name="Pat",
            last_name=user.username[-4:],
            relation="self",
            gender="male",
            age_years=30,
        )
        if city or pincode:
            PatientAddress.objects.create(
                account=account,
                address_type="home",
                city=city,
                pincode=pincode,
                state="Maharashtra" if city else None,
            )
        return account

    def _assert_no_clinical(self, payload):
        blob = str(payload).lower()
        for key in CLINICAL_KEYS:
            self.assertNotIn(key, blob)

    def test_overview_counts_unique_accounts_and_mutually_exclusive_sources(self):
        doctor_account = self._account(created_by=self.doctor_user, source="doctor", city="Pune", pincode="411001")
        PatientProfile.objects.create(
            account=doctor_account,
            first_name="Child",
            last_name="Rao",
            relation="child",
            gender="male",
            age_years=8,
        )
        self._account(created_by=self.helpdesk_user, source="doctor", city="Pune", pincode="411002")
        self_user = self._user("9000000599", "Self", "User", "patient")
        self_account = self._account(created_by=self_user, source="self", city="Mumbai", pincode="400001", user=self_user)
        self.assertEqual(self_account.user_id, self_user.id)
        self._account(created_by=None, source="doctor")

        response = self.client.get("/api/superadmin/patients/overview/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        self.assertEqual(data["total_accounts"], 4)
        self.assertEqual(data["family_profiles"], 5)
        self.assertEqual(data["added_by_doctors"], 1)
        self.assertEqual(data["clinic_staff_added"], 1)
        self.assertEqual(data["self_registered"], 1)
        self.assertEqual(data["unknown_source"], 1)
        self.assertEqual(
            data["added_by_doctors"] + data["clinic_staff_added"] + data["self_registered"] + data["unknown_source"],
            data["total_accounts"],
        )
        self._assert_no_clinical(data)

    def test_helpdesk_created_rows_tagged_doctor_still_count_as_clinic(self):
        self._account(created_by=self.helpdesk_user, source="doctor", city="Pune", pincode="411001")
        overview = self.client.get("/api/superadmin/patients/overview/")
        self.assertEqual(overview.data["clinic_staff_added"], 1)
        self.assertEqual(overview.data["added_by_doctors"], 0)
        directory = self.client.get("/api/superadmin/patients/", {"source": "clinic"})
        self.assertEqual(directory.data["count"], 1)
        self.assertEqual(directory.data["results"][0]["source"], "clinic")

    def test_directory_search_filters_and_hides_clinical_fields(self):
        account = self._account(created_by=self.doctor_user, source="doctor", city="Pune", pincode="411001")
        profile = account.profiles.get(relation="self")
        response = self.client.get("/api/superadmin/patients/", {"search": profile.public_id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        row = response.data["results"][0]
        self.assertEqual(row["city"], "Pune")
        self.assertEqual(row["pincode"], "411001")
        self.assertEqual(row["source"], "doctor")
        self._assert_no_clinical(response.data)

        city = self.client.get("/api/superadmin/patients/", {"city": "Pune"})
        self.assertEqual(city.data["count"], 1)
        inactive = self._account(created_by=self.doctor_user, source="doctor", active=False)
        filtered = self.client.get("/api/superadmin/patients/", {"active": "false"})
        self.assertEqual(filtered.data["count"], 1)
        self.assertEqual(filtered.data["results"][0]["id"], str(inactive.id))

    def test_detail_returns_identity_and_profiles_only(self):
        account = self._account(created_by=self.doctor_user, source="doctor", city="Pune", pincode="411001")
        PatientProfile.objects.create(
            account=account,
            first_name="Spouse",
            last_name="Rao",
            relation="spouse",
            gender="female",
            age_years=28,
        )
        response = self.client.get(f"/api/superadmin/patients/{account.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["profiles"]), 2)
        self.assertIn("relation", response.data["profiles"][0])
        self._assert_no_clinical(response.data)

    def test_geography_uses_home_address_then_oldest_with_place(self):
        account = self._account(created_by=self.doctor_user, source="doctor")
        PatientAddress.objects.create(
            account=account,
            address_type="work",
            city="Nashik",
            pincode="422001",
            state="Maharashtra",
        )
        PatientAddress.objects.create(
            account=account,
            address_type="home",
            city="Pune",
            pincode="411001",
            state="Maharashtra",
        )
        self._account(created_by=None, source="self")
        response = self.client.get("/api/superadmin/patients/geography/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        cities = {row["city"]: row for row in response.data["cities"]}
        self.assertEqual(cities["Pune"]["count"], 1)
        self.assertNotIn("Nashik", cities)
        self.assertEqual(cities["Unknown"]["count"], 1)
        pincodes = {row["pincode"]: row for row in response.data["pincodes"]}
        self.assertEqual(pincodes["411001"]["doctor"], 1)

    def test_doctor_and_clinic_acquisition_keep_mapped_counts_separate(self):
        self._account(created_by=self.doctor_user, source="doctor")
        self._account(created_by=self.multi_doctor_user, source="doctor")
        self._account(created_by=self.helpdesk_user, source="clinic")

        doctors = self.client.get("/api/superadmin/patients/doctors/")
        self.assertEqual(doctors.status_code, status.HTTP_200_OK)
        by_id = {row["id"]: row for row in doctors.data["results"]}
        self.assertEqual(by_id[str(self.doctor.id)]["total_added"], 1)
        self.assertEqual(by_id[str(self.multi_doctor.id)]["total_added"], 1)
        self.assertEqual(sum(row["total_added"] for row in doctors.data["results"]), 2)

        clinics = self.client.get("/api/superadmin/patients/clinics/")
        self.assertEqual(clinics.status_code, status.HTTP_200_OK)
        clinic_rows = {row["id"]: row for row in clinics.data["results"]}
        sunrise = clinic_rows[str(self.clinic_a.id)]
        self.assertEqual(sunrise["clinic_staff_added"], 1)
        self.assertEqual(sunrise["doctor_mapped"], 1)
        self.assertEqual(sunrise["total_associated"], 2)
        self.assertNotIn(str(self.clinic_b.id), clinic_rows)

        overview = self.client.get("/api/superadmin/patients/overview/")
        self.assertEqual(overview.data["added_by_doctors"], 2)
        self.assertEqual(overview.data["clinic_staff_added"], 1)

        drill = self.client.get(f"/api/superadmin/patients/doctors/{self.doctor.id}/")
        self.assertEqual(drill.status_code, status.HTTP_200_OK)
        self.assertEqual(drill.data["total_added"], 1)
        self.assertEqual(drill.data["patients"][0]["source"], "doctor")
        self._assert_no_clinical(drill.data)

    def test_non_super_admin_cannot_call_patient_apis(self):
        for user in (self.doctor_user, self.helpdesk_user):
            self._auth(user)
            response = self.client.get("/api/superadmin/patients/overview/")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        clinic_admin = self._user("9000000505", "Clinic", "Admin", "clinic_admin")
        self._auth(clinic_admin)
        self.assertEqual(self.client.get("/api/superadmin/patients/").status_code, status.HTTP_403_FORBIDDEN)
        labadmin = self._user("9000000506", "Lab", "Admin", "labadmin")
        self._auth(labadmin)
        self.assertEqual(self.client.get("/api/superadmin/patients/geography/").status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_page_does_not_500(self):
        response = self.client.get("/api/superadmin/patients/", {"page": "abc", "page_size": "nope"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["page"], 1)

    def test_self_register_sets_created_by_and_self_source(self):
        user = self._user("9000000510", "Self", "Reg", "patient")
        self._auth(user)
        response = self.client.post("/api/patients/register/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        account = PatientAccount.objects.get(user=user)
        self.assertEqual(account.created_by_id, user.id)
        self.assertEqual(account.onboarding_source, "self")

    def test_helpdesk_create_writes_clinic_source_and_later_profile_keeps_attribution(self):
        self._auth(self.helpdesk_user)
        response = self.client.post(
            "/api/patients/create/",
            {
                "mobile": "9000000511",
                "first_name": "Kiran",
                "last_name": "Patil",
                "gender": "female",
                "age_years": 32,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        account = PatientAccount.objects.get(id=response.data["patient_account_id"])
        self.assertEqual(account.created_by_id, self.helpdesk_user.id)
        self.assertEqual(account.onboarding_source, "clinic")

        original_created_by = account.created_by_id
        original_source = account.onboarding_source
        PatientProfile.objects.create(
            account=account,
            first_name="Family",
            last_name="Patil",
            relation="spouse",
            gender="male",
            age_years=34,
        )
        account.refresh_from_db()
        self.assertEqual(account.created_by_id, original_created_by)
        self.assertEqual(account.onboarding_source, original_source)

    def test_doctor_create_writes_doctor_source(self):
        self._auth(self.doctor_user)
        response = self.client.post(
            "/api/patients/create/",
            {
                "mobile": "9000000512",
                "first_name": "Meera",
                "last_name": "Joshi",
                "gender": "female",
                "age_years": 41,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        account = PatientAccount.objects.get(id=response.data["patient_account_id"])
        self.assertEqual(account.created_by_id, self.doctor_user.id)
        self.assertEqual(account.onboarding_source, "doctor")

    def test_overview_total_patients_is_unique_account_count(self):
        self._account(created_by=self.doctor_user, source="doctor")
        response = self.client.get("/api/superadmin/overview/")
        metrics = {item["key"]: item for item in response.data["metrics"]}
        self.assertEqual(metrics["total_patients"]["status"], "connected")
        self.assertEqual(metrics["total_patients"]["value"], PatientAccount.objects.count())
