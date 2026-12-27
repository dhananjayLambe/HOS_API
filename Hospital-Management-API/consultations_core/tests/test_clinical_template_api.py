"""Tests for POST/GET /api/consultations/clinical-templates/."""

import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from consultations_core.models.clinical_templates import ClinicalTemplate
from doctor.models import doctor as DoctorModel

User = get_user_model()

CLINICAL_TEMPLATES_URL = "/api/consultations/clinical-templates/"


def _make_doctor_client():
    g, _ = Group.objects.get_or_create(name="doctor")
    u = User.objects.create_user(
        username=f"doc_ct_{uuid.uuid4().hex[:12]}",
        password="testpass123",
        first_name="Doc",
        last_name="Test",
    )
    u.groups.add(g)
    DoctorModel.objects.create(user=u)
    client = APIClient()
    client.force_authenticate(user=u)
    return client, u


class ClinicalTemplateAPITests(TestCase):
    def test_post_creates_template(self):
        client, user = _make_doctor_client()
        payload = {
            "name": "Hypertension Adult",
            "consultation_type": "FULL",
            "template_data": {"diagnosis": [], "advice": "rest"},
        }
        r = client.post(CLINICAL_TEMPLATES_URL, payload, format="json")
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data["name"], "Hypertension Adult")
        self.assertEqual(r.data["consultation_type"], "FULL")
        obj = ClinicalTemplate.objects.get(id=r.data["id"])
        self.assertEqual(obj.doctor_id, user.doctor.id)

    def test_post_rejects_empty_template_data(self):
        client, _ = _make_doctor_client()
        r = client.post(
            CLINICAL_TEMPLATES_URL,
            {"name": "X", "consultation_type": "FULL", "template_data": {}},
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_post_rejects_empty_clinical_sections(self):
        client, user = _make_doctor_client()
        r = client.post(
            CLINICAL_TEMPLATES_URL,
            {
                "name": "Empty Sections",
                "consultation_type": "FULL",
                "template_data": {
                    "diagnosis": [],
                    "medicines": [],
                    "investigations": [],
                    "advice": "",
                    "follow_up": "",
                },
            },
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("template_data", r.data)
        self.assertEqual(ClinicalTemplate.objects.filter(doctor=user.doctor).count(), 0)

    def test_post_duplicate_name(self):
        client, user = _make_doctor_client()
        ClinicalTemplate.objects.create(
            doctor=user.doctor,
            name="Dup",
            consultation_type="FULL",
            template_data={"a": 1},
        )
        r = client.post(
            CLINICAL_TEMPLATES_URL,
            {
                "name": "Dup",
                "consultation_type": "QUICK_RX",
                "template_data": {"b": 2},
            },
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", r.data)

    def test_get_list_filters(self):
        client, user = _make_doctor_client()
        ClinicalTemplate.objects.create(
            doctor=user.doctor,
            name="Hypertension Adult",
            consultation_type="FULL",
            template_data={"x": 1},
        )
        ClinicalTemplate.objects.create(
            doctor=user.doctor,
            name="Other",
            consultation_type="QUICK_RX",
            template_data={"y": 1},
        )
        r = client.get(
            CLINICAL_TEMPLATES_URL,
            {"type": "FULL", "search": "hyper"},
        )
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIsInstance(r.data, list)
        self.assertEqual(len(r.data), 1)
        self.assertEqual(r.data[0]["name"], "Hypertension Adult")

    def test_post_rejects_same_content_with_different_name(self):
        client, user = _make_doctor_client()
        template_data = {
            "diagnosis": [
                {
                    "diagnosis_key": "anemia",
                    "diagnosis_label": "Anemia",
                    "diagnosis_type": "provisional",
                    "meta": {},
                    "is_complete": True,
                }
            ],
            "medicines": [
                {
                    "id": "med-1",
                    "name": "Crocin 1000mg Tablet",
                    "is_complete": True,
                    "detail": {
                        "medicine": {
                            "drug_id": "drug-1",
                            "dose_value": 1,
                            "dose_unit_id": "tablet",
                            "frequency_id": "BD",
                            "duration_value": 5,
                            "duration_unit": "days",
                            "route_id": "oral",
                            "instructions": "Take after meals",
                        }
                    },
                }
            ],
            "investigations": [],
            "advice": "Rest",
            "follow_up": "",
        }
        ClinicalTemplate.objects.create(
            doctor=user.doctor,
            name="URI Pack",
            consultation_type="FULL",
            template_data=template_data,
        )
        equivalent = {
            **template_data,
            "diagnosis": [
                {
                    "diagnosis_key": "anemia",
                    "diagnosis_label": "Anemia",
                    "diagnosis_type": "provisional",
                    "meta": {
                        "notes": "",
                        "status": "provisional",
                        "chronic": False,
                        "primary": False,
                    },
                    "is_complete": True,
                }
            ],
        }
        r = client.post(
            CLINICAL_TEMPLATES_URL,
            {
                "name": "Another Name",
                "consultation_type": "FULL",
                "template_data": equivalent,
            },
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(r.data["detail"], "An identical prescription template already exists.")
        self.assertEqual(ClinicalTemplate.objects.filter(doctor=user.doctor).count(), 1)

    def test_post_allows_same_medicines_with_different_dose(self):
        client, user = _make_doctor_client()
        ClinicalTemplate.objects.create(
            doctor=user.doctor,
            name="Dose One",
            consultation_type="FULL",
            template_data={
                "medicines": [
                    {
                        "name": "Crocin 1000mg Tablet",
                        "detail": {"medicine": {"drug_id": "drug-1", "dose_value": 1}},
                    }
                ]
            },
        )
        r = client.post(
            CLINICAL_TEMPLATES_URL,
            {
                "name": "Dose Two",
                "consultation_type": "FULL",
                "template_data": {
                    "medicines": [
                        {
                            "name": "Crocin 1000mg Tablet",
                            "detail": {"medicine": {"drug_id": "drug-1", "dose_value": 2}},
                        }
                    ]
                },
            },
            format="json",
        )
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)

    def test_post_allows_same_content_for_different_doctors(self):
        client_a, user_a = _make_doctor_client()
        client_b, _ = _make_doctor_client()
        payload = {
            "name": "Shared Snapshot",
            "consultation_type": "FULL",
            "template_data": {"advice": "Rest", "medicines": [{"name": "Crocin"}]},
        }
        first = client_a.post(CLINICAL_TEMPLATES_URL, payload, format="json")
        second = client_b.post(CLINICAL_TEMPLATES_URL, payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ClinicalTemplate.objects.filter(doctor=user_a.doctor).count(), 1)

    def test_get_returns_bare_list_not_paginated(self):
        client, user = _make_doctor_client()
        ClinicalTemplate.objects.create(
            doctor=user.doctor,
            name="T",
            consultation_type="FULL",
            template_data={"k": 1},
        )
        r = client.get(CLINICAL_TEMPLATES_URL)
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertIsInstance(r.data, list)
