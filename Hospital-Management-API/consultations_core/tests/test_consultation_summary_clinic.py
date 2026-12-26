import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase

from clinic.models import Clinic, ClinicAddress
from consultations_core.services.consultation_summary_service import _build_clinic
from consultations_core.services.encounter_service import EncounterService
from patient_account.models import PatientAccount, PatientProfile

User = get_user_model()


class ConsultationSummaryClinicTests(TestCase):
    def _encounter_with_address(self, **address_fields):
        clinic = Clinic.objects.create(name=f"Clinic {uuid.uuid4().hex[:6]}")
        ClinicAddress.objects.create(clinic=clinic, **address_fields)
        patient_user = User.objects.create_user(
            username=f"pat_clinic_{uuid.uuid4().hex[:10]}",
            password="testpass123",
            first_name="Pat",
            last_name="Summary",
        )
        account = PatientAccount.objects.create(user=patient_user)
        account.clinics.add(clinic)
        profile = PatientProfile.objects.create(
            account=account,
            first_name="Pat",
            last_name="Summary",
            relation="self",
            gender="male",
            age_years=30,
        )
        return EncounterService.create_encounter(
            clinic=clinic,
            patient_account=account,
            patient_profile=profile,
        )

    def test_clinic_address_keeps_locality_and_city_only(self):
        encounter = self._encounter_with_address(
            address="2354 C Ward",
            address2="Shaniwar Peth",
            city="Kolhapur",
            state="Maharashtra",
            pincode="416002",
        )

        payload = _build_clinic(encounter)

        self.assertEqual(payload["address"], "2354 C Ward, Shaniwar Peth, Kolhapur")
        self.assertNotIn("Maharashtra", payload["address"])
        self.assertNotIn("416002", payload["address"])

    def test_clinic_address_skips_na_locality_parts(self):
        encounter = self._encounter_with_address(
            address="NA",
            address2="NA",
            city="Kolhapur",
            state="Maharashtra",
            pincode="416002",
        )

        payload = _build_clinic(encounter)

        self.assertEqual(payload["address"], "Kolhapur")
