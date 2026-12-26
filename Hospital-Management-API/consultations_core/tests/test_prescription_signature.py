import uuid
from io import BytesIO

from django.core.files.base import ContentFile
from django.template.loader import render_to_string
from django.test import TestCase
from PIL import Image

from clinic.models import Clinic
from consultations_core.models.consultation import Consultation
from consultations_core.services.consultation_summary_service import build_consultation_summary
from consultations_core.services.encounter_service import EncounterService
from consultations_core.services.prescription_branding import with_prescription_branding
from doctor.models import KYCStatus
from doctor.models import doctor as DoctorModel
from patient_account.models import PatientAccount, PatientProfile
from django.contrib.auth import get_user_model

User = get_user_model()


def _png_bytes():
    buffer = BytesIO()
    Image.new("RGBA", (220, 70), (0, 0, 128, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


class PrescriptionSignatureTests(TestCase):
    def _consultation(self, *, with_signature: bool):
        clinic = Clinic.objects.create(name=f"Clinic {uuid.uuid4().hex[:6]}")
        doctor_user = User.objects.create_user(
            username=f"doc_rxsig_{uuid.uuid4().hex[:10]}",
            password="testpass123",
            first_name="Dhananjay",
            last_name="Lambe",
        )
        doctor = DoctorModel.objects.create(
            user=doctor_user,
            title="Consultant Physician",
            primary_specialization="General",
        )
        doctor.clinics.add(clinic)
        if with_signature:
            kyc_status = KYCStatus.objects.create(doctor=doctor)
            doctor_uuid = str(doctor.id).replace("-", "")
            kyc_status.digital_signature.save(
                f"{doctor_uuid}_signature.png",
                ContentFile(_png_bytes()),
                save=True,
            )

        patient_user = User.objects.create_user(
            username=f"pat_rxsig_{uuid.uuid4().hex[:10]}",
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
        encounter = EncounterService.create_encounter(
            clinic=clinic,
            patient_account=account,
            patient_profile=profile,
            doctor=doctor,
        )
        return Consultation.objects.create(encounter=encounter)

    def test_uploaded_signature_appears_in_prescription_html_and_pdf(self):
        consultation = self._consultation(with_signature=True)
        summary = build_consultation_summary(consultation_id=consultation.id, profile="preview_pdf")
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(summary),
        )

        self.assertIn('class="signature-image"', html)
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("Dr. Dhananjay Lambe", html)
        self.assertNotIn("___________________", html)

        from weasyprint import HTML

        document = HTML(string=html, base_url="/").render()
        self.assertEqual(len(document.pages), 1)

    def test_missing_signature_keeps_placeholder_and_pdf_generation(self):
        consultation = self._consultation(with_signature=False)
        summary = build_consultation_summary(consultation_id=consultation.id, profile="preview_pdf")
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(summary),
        )

        self.assertNotIn('class="signature-image"', html)
        self.assertIn("___________________", html)

        from weasyprint import HTML

        document = HTML(string=html, base_url="/").render()
        self.assertEqual(len(document.pages), 1)
