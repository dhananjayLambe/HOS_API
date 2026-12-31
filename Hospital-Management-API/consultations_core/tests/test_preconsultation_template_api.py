"""Tests for GET /api/consultations/pre-consult/template/ specialty resolution."""

import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase, TestCase
from rest_framework import status
from rest_framework.test import APIClient

from consultations_core.services.metadata_loader import MetadataLoader
from consultations_core.services.preconsultation_specialty import (
    resolve_preconsultation_specialty,
)
from doctor.models import doctor as DoctorModel

User = get_user_model()

TEMPLATE_URL = "/api/consultations/pre-consult/template/"


def _make_doctor_client(primary_specialization="General"):
    g, _ = Group.objects.get_or_create(name="doctor")
    u = User.objects.create_user(
        username=f"doc_pct_{uuid.uuid4().hex[:12]}",
        password="testpass123",
        first_name="Doc",
        last_name="Test",
    )
    u.groups.add(g)
    DoctorModel.objects.create(user=u, primary_specialization=primary_specialization)
    client = APIClient()
    client.force_authenticate(user=u)
    return client, u


class PreConsultationSpecialtyResolverTests(SimpleTestCase):
    def setUp(self):
        self.specialty_cfg = MetadataLoader.get("pre_consultation/specialty_config.json")

    def test_general_maps_to_physician(self):
        key, used_fallback = resolve_preconsultation_specialty("General", self.specialty_cfg)
        self.assertEqual(key, "physician")
        self.assertFalse(used_fallback)

    def test_general_practitioner_and_gen_map_to_physician(self):
        for raw in ("General Practitioner", "GEN", "gp"):
            key, used_fallback = resolve_preconsultation_specialty(raw, self.specialty_cfg)
            self.assertEqual(key, "physician", raw)
            self.assertFalse(used_fallback, raw)

    def test_configured_specialty_is_unchanged(self):
        key, used_fallback = resolve_preconsultation_specialty("gynecology", self.specialty_cfg)
        self.assertEqual(key, "gynecology")
        self.assertFalse(used_fallback)

    def test_unknown_specialty_falls_back_to_physician(self):
        key, used_fallback = resolve_preconsultation_specialty("Cardiologist", self.specialty_cfg)
        self.assertEqual(key, "physician")
        self.assertTrue(used_fallback)


class PreConsultationTemplateAPITests(TestCase):
    def test_default_general_doctor_gets_physician_template(self):
        client, _ = _make_doctor_client("General")
        response = client.get(TEMPLATE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["specialty"], "physician")
        sections = [item["section"] for item in response.data["template"]["sections"]]
        self.assertIn("vitals", sections)

    def test_general_practitioner_gets_physician_template(self):
        client, _ = _make_doctor_client("General Practitioner")
        response = client.get(TEMPLATE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["specialty"], "physician")

    def test_gynecology_doctor_keeps_gynecology_template(self):
        client, _ = _make_doctor_client("gynecology")
        response = client.get(TEMPLATE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["specialty"], "gynecology")
