import re
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.test import SimpleTestCase

from consultations_core.services.prescription_branding import (
    LOGO_FILENAME,
    STATIC_LOGO_PATH,
    ensure_prescription_logo_in_media,
    get_prescription_brand_logo_src,
    with_prescription_branding,
)


def _sample_prescription_summary():
    return {
        "clinic": {
            "name": "Test Clinic 1",
            "address": "2354 c ward shaniwar peth, kolhapur",
            "contact": "1234567802",
            "email": "clinic@example.com",
        },
        "doctor": {
            "full_name": "Dhananjay Lambe",
            "qualification": "Consultant Physician",
            "registration_number": "1234567890",
            "mobile": "9599887761",
        },
        "patient": {
            "full_name": "Rachana lambe",
            "age_display": "31y",
            "gender": "female",
        },
        "visit": {"date_display": "26 Dec 2026", "time_display": "4:27 PM"},
        "vitals": {},
        "diagnoses": [
            {"name": "Upper Respiratory Tract Infection (URTI)"},
            {"name": "Anemia"},
        ],
        "prescriptions": [
            {
                "drug_name": "Crocin 1000mg Tablet",
                "dose_display_numeric": "1 tablet (1-0-1)",
                "duration_display": "5 days",
                "instructions": "Take after meals",
            },
            {
                "drug_name": "Augmentin 1000 Duo Tablet",
                "dose_display_numeric": "1 tablet (1-0-1)",
                "duration_display": "5 days",
                "instructions": "Take after meals",
            },
            {
                "drug_name": "Allegra 120mg Tablet",
                "dose_display_numeric": "1 tablet (1-0-1)",
                "duration_display": "5 days",
                "instructions": "Take after meals",
            },
            {
                "drug_name": "Dolo 1000mg Tablet",
                "dose_display_numeric": "1 tablet (1-0-1)",
                "duration_display": "5 days",
                "instructions": "Take after meals",
            },
        ],
        "investigations": [
            {"name": "CBC"},
            {"name": "CT Abdomen"},
            {"name": "Complete Blood Count"},
        ],
        "instructions": [
            {"text": "Complete full course of prescribed medicines"},
            {"text": "Increase dietary fiber intake"},
        ],
        "follow_up": {"date_display": "As advised"},
        "prescription": {"is_cancelled": False, "pnr": "261226-KLH-000123-RX1"},
    }


def _doctor_header_blocks(html: str) -> list[str]:
    return re.findall(r'<div class="doctor-right">.*?</div>\s*</div>', html, flags=re.S)


class PrescriptionBrandingTests(SimpleTestCase):
    def test_logo_is_copied_to_media_and_exposed_as_data_uri(self):
        self.assertTrue(STATIC_LOGO_PATH.is_file())

        media_path = ensure_prescription_logo_in_media()
        self.assertIsNotNone(media_path)
        self.assertEqual(media_path, Path(settings.MEDIA_ROOT) / "branding" / LOGO_FILENAME)
        self.assertTrue(media_path.is_file())
        self.assertEqual(media_path.read_bytes(), STATIC_LOGO_PATH.read_bytes())

        logo_src = get_prescription_brand_logo_src()
        self.assertTrue(logo_src.startswith("data:image/png;base64,"))

        branded = with_prescription_branding({"doctor": {"full_name": "Asha"}})
        self.assertEqual(branded["doctor"]["full_name"], "Asha")
        self.assertEqual(branded["brand_logo_src"], logo_src)

    def test_prescription_html_places_logo_opposite_signature(self):
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(_sample_prescription_summary()),
        )
        self.assertIn('alt="BiggCare AI"', html)
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("___________________", html)
        self.assertIn("Consultant Physician", html)
        self.assertIn("This prescription was generated electronically through BiggCare AI EMR.", html)
        self.assertIn("Digitally Generated Prescription", html)
        self.assertIn("Issued through BiggCare AI EMR", html)
        self.assertIn("<b>PNR:</b> 261226-KLH-000123-RX1", html)
        self.assertNotIn("Valid if digitally verified.", html)
        self.assertNotIn("Digitally Signed", html)
        self.assertNotIn("Verified prescription", html)
        self.assertNotIn("Digitally authenticated", html)

        from weasyprint import HTML

        document = HTML(string=html, base_url="/").render()
        self.assertEqual(len(document.pages), 1)

    def test_prescription_html_left_aligns_doctor_header_details(self):
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(_sample_prescription_summary()),
        )
        self.assertIn(".doctor-right {\n            text-align: left;", html)
        header_blocks = _doctor_header_blocks(html)
        self.assertEqual(len(header_blocks), 2)
        for block in header_blocks:
            self.assertIn("Dr. Dhananjay Lambe", block)
            self.assertIn("Consultant Physician", block)
            self.assertIn("Reg No: 1234567890", block)
            self.assertIn("Mobile: 9599887761", block)
            self.assertNotIn(">-<", block)

        from weasyprint import HTML

        document = HTML(string=html, base_url="/").render()
        self.assertEqual(len(document.pages), 1)

    def test_prescription_html_omits_missing_doctor_header_lines(self):
        summary = _sample_prescription_summary()
        summary["doctor"] = {
            "full_name": "Asha Mehta",
            "qualification": "",
            "registration_number": "",
            "mobile": "",
        }
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(summary),
        )
        header_blocks = _doctor_header_blocks(html)
        self.assertEqual(len(header_blocks), 2)
        for block in header_blocks:
            self.assertIn("Dr. Asha Mehta", block)
            self.assertNotIn("Consultant Physician", block)
            self.assertNotIn("Reg No:", block)
            self.assertNotIn("Mobile:", block)
            self.assertNotIn(">-</", block)

    def test_prescription_html_applies_subtle_purple_header_styling(self):
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(_sample_prescription_summary()),
        )
        self.assertIn("color: #512080;", html)
        self.assertIn("background: #fff;", html)
        self.assertNotIn("#F8F5FC", html)
        self.assertIn("border-bottom: 1px solid #BBA4D2;", html)
        self.assertIn(
            ".clinic-name {\n            font-size: 20px;\n            font-weight: bold;\n            color: #512080;",
            html,
        )
        self.assertIn(
            ".doctor-name {\n            font-weight: bold;\n            font-size: 15px;\n            color: #512080;",
            html,
        )
        self.assertIn(".clinic-details {\n            font-size: 13px;\n            margin-top: 3px;\n            color: #000;", html)
        self.assertIn(".doctor-details {\n            font-size: 11px;\n            color: #000;", html)
        self.assertNotIn("linear-gradient", html)
        self.assertIn("Test Clinic 1", html)
        self.assertIn("Dr. Dhananjay Lambe", html)

        from weasyprint import HTML

        document = HTML(string=html, base_url="/").render()
        self.assertEqual(len(document.pages), 1)

    def test_prescription_html_wraps_long_doctor_header_without_extra_page(self):
        summary = _sample_prescription_summary()
        summary["doctor"]["full_name"] = (
            "Dhananjay Venkateshwarulu Lambe-Krishnan Extraordinarily Long Display Name"
        )
        summary["doctor"]["qualification"] = (
            "Consultant Interventional Cardiologist and Cardiac Electrophysiologist"
        )
        html = render_to_string(
            "prescriptions/prescription.html",
            with_prescription_branding(summary),
        )
        self.assertIn("overflow-wrap: anywhere;", html)
        self.assertIn(summary["doctor"]["qualification"], html)

        from weasyprint import HTML

        document = HTML(string=html, base_url="/").render()
        self.assertEqual(len(document.pages), 1)
