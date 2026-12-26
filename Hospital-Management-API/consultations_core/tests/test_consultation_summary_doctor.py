import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase

from clinic.models import Clinic
from consultations_core.services.consultation_summary_service import _build_doctor
from consultations_core.services.encounter_service import EncounterService
from doctor.models import Registration
from doctor.models import doctor as DoctorModel
from patient_account.models import PatientAccount, PatientProfile

User = get_user_model()


class ConsultationSummaryDoctorTests(TestCase):
    def _encounter(self, *, doctor=None):
        clinic = Clinic.objects.create(name=f"Clinic {uuid.uuid4().hex[:6]}")
        patient_user = User.objects.create_user(
            username=f"pat_doc_{uuid.uuid4().hex[:10]}",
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
            doctor=doctor,
        )

    def test_build_doctor_uses_record_values_including_unverified_registration(self):
        user = User.objects.create_user(
            username="9599887761",
            password="testpass123",
            first_name="Dhananjay",
            last_name="Lambe",
        )
        doctor = DoctorModel.objects.create(
            user=user,
            title="Consultant Physician",
            primary_specialization="General",
            secondary_mobile_number="NA",
        )
        Registration.objects.create(
            doctor=doctor,
            medical_registration_number=f"REG{uuid.uuid4().hex[:10]}",
            medical_council="MMC",
            is_verified=False,
        )
        registration_number = doctor.registration.medical_registration_number

        payload = _build_doctor(self._encounter(doctor=doctor))

        self.assertEqual(payload["full_name"], "Dhananjay Lambe")
        self.assertEqual(payload["qualification"], "Consultant Physician")
        self.assertEqual(payload["registration_number"], registration_number)
        self.assertEqual(payload["mobile"], "9599887761")

    def test_build_doctor_returns_empty_strings_instead_of_placeholders(self):
        user = User.objects.create_user(
            username=f"doc_empty_{uuid.uuid4().hex[:10]}",
            password="testpass123",
            first_name="Asha",
            last_name="Mehta",
        )
        doctor = DoctorModel.objects.create(
            user=user,
            title="NA",
            primary_specialization="NA",
            secondary_mobile_number="NA",
        )

        payload = _build_doctor(self._encounter(doctor=doctor))

        self.assertEqual(payload["full_name"], "Asha Mehta")
        self.assertEqual(payload["qualification"], "")
        self.assertEqual(payload["registration_number"], "")
        self.assertEqual(payload["mobile"], "")
        self.assertNotIn(payload["qualification"], {"-", "NA", "None", "null"})
        self.assertNotIn(payload["registration_number"], {"-", "NA", "None", "null"})
        self.assertNotIn(payload["mobile"], {"-", "NA", "None", "null"})

    def test_build_doctor_handles_missing_doctor(self):
        payload = _build_doctor(self._encounter(doctor=None))
        self.assertEqual(
            payload,
            {
                "full_name": "",
                "qualification": "",
                "registration_number": "",
                "mobile": "",
            },
        )
