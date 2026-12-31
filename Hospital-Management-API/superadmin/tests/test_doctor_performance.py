"""Super Admin doctor performance metric, permission, and non-mutation tests."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timezone as dt_timezone
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from appointments.models import Appointment
from clinic.models import Clinic
from consultations_core.models.consultation import Consultation
from consultations_core.models.encounter import ClinicalEncounter
from consultations_core.models.investigation import (
    ConsultationInvestigations,
    CustomInvestigation,
    InvestigationItem,
    InvestigationSource,
    InvestigationStatus,
)
from consultations_core.models.prescription import Prescription, PrescriptionLine, PrescriptionStatus
from consultations_core.services.encounter_service import EncounterService
from diagnostics_engine.models import (
    DiagnosticCategory,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticOrderTestLine,
    DiagnosticPackage,
    DiagnosticServiceMaster,
)
from diagnostics_engine.models.choices import OrderLineType, OrderStatus
from doctor.models import doctor as Doctor
from medicines.models.masters import DoseUnitMaster, FrequencyMaster, RouteMaster
from patient_account.models import PatientAccount, PatientProfile


CLINICAL_KEYS = {
    "closure_note",
    "clinical_notes",
    "diagnosis",
    "instructions",
    "notes",
    "advice",
    "diet",
    "precautions",
    "structured_result",
    "report_file",
    "file_url",
}


def _walk_keys(payload):
    if isinstance(payload, dict):
        for key, value in payload.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(payload, list):
        for item in payload:
            yield from _walk_keys(item)


class SuperAdminDoctorPerformanceTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000921", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        self.clinic = Clinic.objects.create(
            name="Performance Clinic",
            contact_number_primary="9876543210",
            email_address="perfclinic@example.com",
            registration_number="REG-PERF-1",
        )
        self.other_clinic = Clinic.objects.create(
            name="Other Clinic",
            contact_number_primary="9876543211",
            email_address="otherclinic@example.com",
            registration_number="REG-PERF-2",
        )
        self.doctor = self._doctor("9000000922", "Asha", "Rao", "General")
        self.other_doctor = self._doctor("9000000923", "Vikram", "Shah", "Cardiologist")
        self.category = DiagnosticCategory.objects.create(name="Haematology Perf", code=f"C-{uuid.uuid4().hex[:6]}")
        self.cbc = DiagnosticServiceMaster.objects.create(
            code=f"cbc_{uuid.uuid4().hex[:6]}",
            name="CBC",
            category=self.category,
            tat_hours_default=24,
        )
        self.package = DiagnosticPackage.objects.create(
            lineage_code=f"PKG-{uuid.uuid4().hex[:6]}",
            category=self.category,
            name="Health Panel",
        )
        self.dose_unit = DoseUnitMaster.objects.order_by("id").first() or DoseUnitMaster.objects.create(
            name=f"tab-{uuid.uuid4().hex[:6]}"
        )
        self.route = RouteMaster.objects.order_by("id").first()
        if self.route is None:
            created = RouteMaster.objects.bulk_create(
                [RouteMaster(code=f"PO-{uuid.uuid4().hex[:6]}", name=f"oral-{uuid.uuid4().hex[:6]}", search_vector="oral")]
            )
            self.route = created[0]
        self.frequency = FrequencyMaster.objects.order_by("id").first()
        if self.frequency is None:
            created = FrequencyMaster.objects.bulk_create(
                [
                    FrequencyMaster(
                        code=f"OD-{uuid.uuid4().hex[:6]}",
                        display_name=f"once-{uuid.uuid4().hex[:6]}",
                        search_vector="once",
                    )
                ]
            )
            self.frequency = created[0]
        self.phone_seq = 9300000000

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _doctor(self, phone, first_name, last_name, specialty):
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name=first_name,
            last_name=last_name,
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        user.groups.add(group)
        row = Doctor.objects.create(user=user, primary_specialization=specialty)
        row.clinics.add(self.clinic)
        return row

    def _patient(self, clinic=None):
        self.phone_seq += 1
        phone = str(self.phone_seq)
        user = User.objects.create_user(username=phone, password="testpass123", first_name="Riya", last_name="Shah")
        group, _ = Group.objects.get_or_create(name="patient")
        user.groups.add(group)
        account = PatientAccount.objects.create(user=user)
        clinic = clinic or self.clinic
        account.clinics.add(clinic)
        profile = PatientProfile.objects.create(
            account=account,
            first_name="Riya",
            last_name="Shah",
            relation="self",
            gender="female",
            date_of_birth=date(1994, 6, 15),
        )
        return account, profile

    def _encounter(self, *, doctor=None, clinic=None, encounter_type="walk_in", appointment=None):
        clinic = clinic or self.clinic
        account, profile = self._patient(clinic)
        encounter = EncounterService.create_encounter(
            clinic=clinic,
            patient_account=account,
            patient_profile=profile,
            doctor=self.doctor if doctor is None else doctor,
            appointment=appointment,
            encounter_type=encounter_type,
            created_by=(doctor or self.doctor).user,
        )
        consultation = Consultation.objects.create(encounter=encounter)
        return encounter, consultation, profile

    def _complete(self, encounter, when=None):
        when = when or timezone.now()
        ClinicalEncounter.objects.filter(pk=encounter.pk).update(
            status="consultation_completed",
            is_active=False,
            consultation_end_time=when,
            completed_at=when,
            updated_at=when,
        )
        encounter.refresh_from_db()
        return encounter

    def _investigations(self, consultation):
        row, _ = ConsultationInvestigations.objects.get_or_create(consultation=consultation)
        return row

    def _next_position(self, consultation):
        last = InvestigationItem.objects.filter(investigations=self._investigations(consultation)).order_by("-position").first()
        return 0 if last is None else last.position + 1

    def _catalog_item(self, consultation, **kwargs):
        kwargs.setdefault("position", self._next_position(consultation))
        return InvestigationItem.objects.create(
            investigations=self._investigations(consultation),
            source=InvestigationSource.CATALOG,
            catalog_item=self.cbc,
            name=self.cbc.name,
            **kwargs,
        )

    def _custom_item(self, consultation):
        custom = CustomInvestigation.objects.create(name="Outside smear", created_by=self.doctor.user, clinic=self.clinic)
        return InvestigationItem.objects.create(
            investigations=self._investigations(consultation),
            source=InvestigationSource.CUSTOM,
            custom_investigation=custom,
            name=custom.name,
            position=self._next_position(consultation),
        )

    def _package_item(self, consultation):
        return InvestigationItem.objects.create(
            investigations=self._investigations(consultation),
            source=InvestigationSource.PACKAGE,
            diagnostic_package=self.package,
            name=self.package.name,
            position=self._next_position(consultation),
        )

    def _order(self, encounter, consultation, profile, doctor=None, source="emr"):
        doctor = doctor or self.doctor
        return DiagnosticOrder.objects.create(
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            encounter=encounter,
            consultation=consultation,
            patient_profile=profile,
            doctor=doctor,
            sample_collection_mode="lab",
            status=OrderStatus.CREATED,
            total_amount_snapshot=Decimal("150.00"),
            final_amount=Decimal("150.00"),
            source=source,
        )

    def _order_item(self, order, *, package=False, doctor_earning="0.00"):
        if package:
            return DiagnosticOrderItem.objects.create(
                order=order,
                line_type=OrderLineType.PACKAGE,
                diagnostic_package=self.package,
                name_snapshot=self.package.name,
                price_snapshot=Decimal("300.00"),
                doctor_earning_snapshot=Decimal(doctor_earning),
                lab_payout_snapshot=Decimal("180.00"),
                platform_earning_snapshot=Decimal("120.00"),
                metadata_snapshot={},
            )
        return DiagnosticOrderItem.objects.create(
            order=order,
            line_type=OrderLineType.TEST,
            service=self.cbc,
            name_snapshot=self.cbc.name,
            price_snapshot=Decimal("75.00"),
            doctor_earning_snapshot=Decimal(doctor_earning),
            lab_payout_snapshot=Decimal("45.00"),
            platform_earning_snapshot=Decimal("30.00"),
            metadata_snapshot={},
        )

    def _finalize_rx(self, consultation, *, cancelled=False, deleted_line=False):
        prescription = Prescription.objects.create(
            consultation=consultation,
            created_by=self.doctor.user,
            status=PrescriptionStatus.DRAFT,
        )
        PrescriptionLine.objects.bulk_create(
            [
                PrescriptionLine(
                    prescription=prescription,
                    drug_name_snapshot="Paracetamol",
                    formulation_snapshot="tablet",
                    dose_value=Decimal("1.00"),
                    dose_unit=self.dose_unit,
                    route=self.route,
                    frequency=self.frequency,
                )
            ]
        )
        now = timezone.now()
        if cancelled:
            Prescription.objects.filter(pk=prescription.pk).update(
                status=PrescriptionStatus.CANCELLED,
                is_active=True,
                cancelled_at=now,
            )
        else:
            Prescription.objects.filter(pk=prescription.pk).update(
                status=PrescriptionStatus.FINALIZED,
                is_active=True,
                finalized_at=now,
            )
        if deleted_line:
            PrescriptionLine.objects.filter(prescription=prescription).update(deleted_at=now)
        prescription.refresh_from_db()
        return prescription

    def _overview(self, **params):
        query = {"period": "all", **params}
        return self.client.get("/api/superadmin/doctor-performance/overview/", query)

    def _snapshot(self):
        return {
            "encounters": list(
                ClinicalEncounter.objects.order_by("id").values("id", "status", "is_active", "updated_at", "doctor_id")
            ),
            "investigations": list(
                InvestigationItem.objects.order_by("id").values(
                    "id", "is_deleted", "status", "diagnostic_order_item_id", "source"
                )
            ),
            "orders": list(DiagnosticOrder.objects.order_by("id").values("id", "status", "updated_at", "source")),
            "order_items": list(DiagnosticOrderItem.objects.order_by("id").values("id", "deleted_at", "status")),
            "prescriptions": list(
                Prescription.objects.order_by("id").values("id", "status", "is_active", "updated_at", "finalized_at")
            ),
            "lines": list(PrescriptionLine.objects.order_by("id").values("id", "deleted_at", "updated_at")),
        }

    def test_completed_consultations_count_terminal_encounters_including_walk_ins(self):
        encounter, _, _ = self._encounter(encounter_type="walk_in")
        self._complete(encounter)
        in_progress, _, _ = self._encounter()
        ClinicalEncounter.objects.filter(pk=in_progress.pk).update(status="consultation_in_progress")
        response = self._overview()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["kpis"]["completed_consultations"], 1)
        self.assertEqual(response.data["consultations"]["visit_types"]["walk_in"], 1)

    def test_linked_appointment_and_encounter_are_not_double_counted(self):
        account, profile = self._patient()
        appointment = Appointment.objects.create(
            patient_account=account,
            patient_profile=profile,
            doctor=self.doctor,
            clinic=self.clinic,
            appointment_date=timezone.localdate(),
            slot_start_time=time(10, 0),
            slot_end_time=time(10, 15),
            status="in_consultation",
            booking_source="online",
            appointment_type="new",
        )
        encounter = EncounterService.create_encounter(
            clinic=self.clinic,
            patient_account=account,
            patient_profile=profile,
            doctor=self.doctor,
            appointment=appointment,
            encounter_type="appointment",
            created_by=self.doctor.user,
        )
        Consultation.objects.create(encounter=encounter)
        self._complete(encounter)
        response = self._overview()
        self.assertEqual(response.data["kpis"]["completed_consultations"], 1)

    def test_in_consultation_is_not_counted_as_completed(self):
        encounter, _, _ = self._encounter()
        ClinicalEncounter.objects.filter(pk=encounter.pk).update(status="consultation_in_progress")
        response = self._overview()
        self.assertEqual(response.data["kpis"]["completed_consultations"], 0)

    def test_cancelled_and_no_show_counts(self):
        cancelled, _, _ = self._encounter()
        ClinicalEncounter.objects.filter(pk=cancelled.pk).update(
            status="cancelled",
            is_active=False,
            cancelled_at=timezone.now(),
        )
        no_show, _, _ = self._encounter()
        ClinicalEncounter.objects.filter(pk=no_show.pk).update(status="no_show", is_active=False)
        account, profile = self._patient()
        Appointment.objects.create(
            patient_account=account,
            patient_profile=profile,
            doctor=self.doctor,
            clinic=self.clinic,
            appointment_date=timezone.localdate(),
            slot_start_time=time(11, 0),
            slot_end_time=time(11, 15),
            status="cancelled",
        )
        response = self._overview()
        self.assertEqual(response.data["consultations"]["cancelled"], 2)
        self.assertEqual(response.data["consultations"]["no_show"], 1)

    def test_investigation_items_stay_separate_from_orders_and_test_lines(self):
        encounter, consultation, profile = self._encounter()
        item = self._catalog_item(consultation)
        order = self._order(encounter, consultation, profile)
        order_item = self._order_item(order)
        DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        InvestigationItem.objects.filter(pk=item.pk).update(diagnostic_order_item=order_item)
        self._complete(encounter)
        response = self._overview()
        self.assertEqual(response.data["kpis"]["tests_prescribed"], 1)
        self.assertEqual(response.data["kpis"]["orders_generated"], 1)
        self.assertEqual(response.data["diagnostics"]["test_lines"], 2)

    def test_package_expansion_does_not_inflate_conversion(self):
        encounter, consultation, profile = self._encounter()
        item = self._package_item(consultation)
        order = self._order(encounter, consultation, profile)
        order_item = self._order_item(order, package=True)
        DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        InvestigationItem.objects.filter(pk=item.pk).update(diagnostic_order_item=order_item)
        response = self._overview()
        self.assertEqual(response.data["diagnostics"]["packages_advised"], 1)
        self.assertEqual(response.data["diagnostics"]["conversion_denominator"], 1)
        self.assertEqual(response.data["diagnostics"]["conversion_numerator"], 1)
        self.assertEqual(response.data["diagnostics"]["test_lines"], 3)
        self.assertEqual(response.data["diagnostics"]["conversion"], 100.0)

    def test_custom_investigations_stay_out_of_conversion_denominator(self):
        encounter, consultation, _ = self._encounter()
        self._custom_item(consultation)
        self._catalog_item(consultation)
        response = self._overview()
        self.assertEqual(response.data["diagnostics"]["custom_advised"], 1)
        self.assertEqual(response.data["kpis"]["tests_prescribed"], 2)
        self.assertEqual(response.data["diagnostics"]["conversion_denominator"], 1)
        self.assertEqual(response.data["diagnostics"]["conversion"], 0.0)

    def test_conversion_is_null_when_denominator_is_zero(self):
        encounter, consultation, _ = self._encounter()
        self._custom_item(consultation)
        response = self._overview()
        self.assertEqual(response.data["diagnostics"]["conversion_denominator"], 0)
        self.assertIsNone(response.data["diagnostics"]["conversion"])

    def test_medicine_counts_use_finalized_prescriptions_and_line_rows(self):
        encounter, consultation, _ = self._encounter()
        self._finalize_rx(consultation)
        cancelled_encounter, cancelled_consultation, _ = self._encounter()
        self._finalize_rx(cancelled_consultation, cancelled=True)
        deleted_encounter, deleted_consultation, _ = self._encounter()
        self._finalize_rx(deleted_consultation, deleted_line=True)
        response = self._overview()
        self.assertEqual(response.data["medicines"]["prescriptions"], 2)
        self.assertEqual(response.data["kpis"]["medicines_prescribed"], 1)
        self.assertEqual(response.data["medicines"]["consultations_with_medicines"], 2)

    @override_settings(TIME_ZONE="Asia/Kolkata", USE_TZ=True)
    def test_date_boundaries_use_time_zone(self):
        encounter, _, _ = self._encounter()
        utc_evening = timezone.make_aware(datetime(2026, 12, 31, 20, 0, 0), dt_timezone.utc)
        self._complete(encounter, when=utc_evening)
        included = self.client.get(
            "/api/superadmin/doctor-performance/overview/",
            {"period": "custom", "date_from": "2027-01-01", "date_to": "2027-01-01"},
        )
        excluded = self.client.get(
            "/api/superadmin/doctor-performance/overview/",
            {"period": "custom", "date_from": "2026-12-31", "date_to": "2026-12-31"},
        )
        self.assertEqual(included.data["kpis"]["completed_consultations"], 1)
        self.assertEqual(excluded.data["kpis"]["completed_consultations"], 0)
        self.assertEqual(included.data["period"]["timezone"], "Asia/Kolkata")

    def test_clinic_doctor_and_specialty_filters(self):
        first, _, _ = self._encounter(doctor=self.doctor, clinic=self.clinic)
        self._complete(first)
        second, _, _ = self._encounter(doctor=self.other_doctor, clinic=self.other_clinic)
        self.other_doctor.clinics.add(self.other_clinic)
        self._complete(second)
        by_doctor = self._overview(doctor_id=str(self.doctor.id))
        by_clinic = self._overview(clinic_id=str(self.other_clinic.id))
        by_specialty = self._overview(specialty="Cardiologist")
        self.assertEqual(by_doctor.data["kpis"]["completed_consultations"], 1)
        self.assertEqual(by_clinic.data["kpis"]["completed_consultations"], 1)
        self.assertEqual(by_specialty.data["kpis"]["completed_consultations"], 1)

    def test_soft_deleted_investigations_are_excluded(self):
        encounter, consultation, _ = self._encounter()
        live = self._catalog_item(consultation)
        deleted = self._catalog_item(consultation)
        InvestigationItem.objects.filter(pk=deleted.pk).update(is_deleted=True, deleted_at=timezone.now())
        response = self._overview()
        self.assertEqual(response.data["kpis"]["tests_prescribed"], 1)
        self.assertEqual(response.data["diagnostics"]["conversion_denominator"], 1)
        self.assertTrue(InvestigationItem.objects.filter(pk=live.pk, is_deleted=False).exists())

    def test_cancelled_or_deleted_order_relationships_do_not_count_as_converted(self):
        encounter, consultation, profile = self._encounter()
        cancelled_item = self._catalog_item(consultation)
        deleted_item = self._catalog_item(consultation)
        cancelled_order = self._order(encounter, consultation, profile)
        cancelled_order_item = self._order_item(cancelled_order)
        DiagnosticOrder.objects.filter(pk=cancelled_order.pk).update(status=OrderStatus.CANCELLED)
        live_order = self._order(encounter, consultation, profile)
        deleted_order_item = self._order_item(live_order)
        DiagnosticOrderItem.objects.filter(pk=deleted_order_item.pk).update(deleted_at=timezone.now())
        InvestigationItem.objects.filter(pk=cancelled_item.pk).update(diagnostic_order_item=cancelled_order_item)
        InvestigationItem.objects.filter(pk=deleted_item.pk).update(diagnostic_order_item=deleted_order_item)
        response = self._overview()
        self.assertEqual(response.data["diagnostics"]["conversion_denominator"], 2)
        self.assertEqual(response.data["diagnostics"]["conversion_numerator"], 0)
        self.assertEqual(response.data["diagnostics"]["conversion"], 0.0)

    def test_403_without_doctor_performance_view(self):
        permission = Permission.objects.get(content_type__app_label="doctor", codename="view_doctor")
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)
        response = self.client.get("/api/superadmin/doctor-performance/overview/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_get_only(self):
        response = self.client.post("/api/superadmin/doctor-performance/overview/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_no_clinical_payload(self):
        encounter, consultation, _ = self._encounter()
        Consultation.objects.filter(pk=consultation.pk).update(closure_note="secret note")
        self._complete(encounter)
        payloads = [
            self.client.get("/api/superadmin/doctor-performance/overview/", {"period": "all"}).data,
            self.client.get("/api/superadmin/doctor-performance/trends/", {"period": "today"}).data,
            self.client.get("/api/superadmin/doctor-performance/doctors/", {"period": "all"}).data,
            self.client.get(f"/api/superadmin/doctor-performance/doctors/{self.doctor.id}/", {"period": "all"}).data,
            self.client.get("/api/superadmin/doctor-performance/filters/").data,
        ]
        for payload in payloads:
            keys = set(_walk_keys(payload))
            self.assertTrue(CLINICAL_KEYS.isdisjoint(keys), keys & CLINICAL_KEYS)

    def test_monitoring_gets_do_not_mutate_source_rows(self):
        encounter, consultation, profile = self._encounter()
        item = self._catalog_item(consultation)
        order = self._order(encounter, consultation, profile)
        order_item = self._order_item(order)
        InvestigationItem.objects.filter(pk=item.pk).update(diagnostic_order_item=order_item)
        self._finalize_rx(consultation)
        self._complete(encounter)
        before = self._snapshot()
        self.client.get("/api/superadmin/doctor-performance/overview/", {"period": "all"})
        self.client.get("/api/superadmin/doctor-performance/trends/", {"period": "this_month"})
        self.client.get("/api/superadmin/doctor-performance/doctors/", {"period": "all"})
        self.client.get(f"/api/superadmin/doctor-performance/doctors/{self.doctor.id}/", {"period": "all"})
        self.client.get("/api/superadmin/doctor-performance/filters/")
        self.assertEqual(before, self._snapshot())

    @override_settings(TIME_ZONE="Asia/Kolkata", USE_TZ=True)
    def test_active_days_and_last_activity_use_django_time_zone(self):
        encounter, consultation, _ = self._encounter()
        first = timezone.make_aware(datetime(2026, 12, 31, 20, 0, 0), dt_timezone.utc)
        second = timezone.make_aware(datetime(2027, 1, 1, 20, 0, 0), dt_timezone.utc)
        self._complete(encounter, when=first)
        InvestigationItem.objects.filter(pk=self._catalog_item(consultation).pk).update(created_at=second)
        response = self.client.get(
            f"/api/superadmin/doctor-performance/doctors/{self.doctor.id}/",
            {"period": "custom", "date_from": "2027-01-01", "date_to": "2027-01-02"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["adoption"]["active_days"], 2)
        self.assertNotEqual(response.data["adoption"]["last_activity"], "Not recorded")
        self.assertIn("+05:30", response.data["adoption"]["last_activity"])
        self.assertEqual(response.data["adoption"]["login_frequency"], "Not recorded")

    def test_overview_returns_period_definitions_and_unavailable_metrics(self):
        response = self.client.get("/api/superadmin/doctor-performance/overview/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["period"]["period"], "this_month")
        self.assertIn("completed_consultations", response.data["metric_definitions"])
        self.assertIn("conversion_denominator", response.data["diagnostics"])
        self.assertTrue(response.data["unavailable"])
        self.assertEqual(response.data["adoption"]["login_frequency"], "Not recorded")

    def test_completed_count_uses_test_line_status_not_order_or_execution(self):
        encounter, consultation, profile = self._encounter()
        order = self._order(encounter, consultation, profile)
        order_item = self._order_item(order)
        line = DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        DiagnosticOrder.objects.filter(pk=order.pk).update(status=OrderStatus.COMPLETED)
        response = self._overview()
        self.assertEqual(response.data["kpis"]["tests_completed"], 0)
        DiagnosticOrderTestLine.objects.filter(pk=line.pk).update(status="completed")
        response = self._overview()
        self.assertEqual(response.data["kpis"]["tests_completed"], 1)
        self.assertEqual(response.data["kpis"]["orders_generated"], 1)

    def test_package_expansion_does_not_multiply_completed_selling_value(self):
        encounter, consultation, profile = self._encounter()
        order = self._order(encounter, consultation, profile)
        order_item = self._order_item(order, package=True)
        first = DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        second = DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        third = DiagnosticOrderTestLine.objects.create(order=order, order_item=order_item, service=self.cbc)
        DiagnosticOrderTestLine.objects.filter(pk__in=[first.pk, second.pk, third.pk]).update(status="completed")
        response = self._overview()
        self.assertEqual(response.data["kpis"]["tests_completed"], 3)
        self.assertEqual(response.data["diagnostics"]["ordered_selling_value"], "300.00")
        self.assertEqual(response.data["diagnostics"]["completed_selling_value"], "300.00")

    def test_cancelled_orders_and_deleted_items_stay_out_of_rupee_totals(self):
        encounter, consultation, profile = self._encounter()
        live_order = self._order(encounter, consultation, profile)
        self._order_item(live_order, doctor_earning="2.00")
        cancelled_order = self._order(encounter, consultation, profile)
        self._order_item(cancelled_order, doctor_earning="9.00")
        DiagnosticOrder.objects.filter(pk=cancelled_order.pk).update(status=OrderStatus.CANCELLED)
        deleted_order = self._order(encounter, consultation, profile)
        deleted_item = self._order_item(deleted_order, doctor_earning="8.00")
        DiagnosticOrderItem.objects.filter(pk=deleted_item.pk).update(deleted_at=timezone.now())
        response = self._overview()
        self.assertEqual(response.data["kpis"]["ordered_selling_value"], "75.00")
        self.assertEqual(response.data["kpis"]["doctor_earning"], "2.00")
        self.assertEqual(response.data["kpis"]["lab_payout"], "45.00")
        self.assertEqual(response.data["kpis"]["platform_earning"], "30.00")

    def test_doctor_earning_sums_recorded_snapshots_including_zero(self):
        encounter, consultation, profile = self._encounter()
        first = self._order(encounter, consultation, profile)
        self._order_item(first, doctor_earning="0.00")
        second = self._order(encounter, consultation, profile)
        self._order_item(second, doctor_earning="4.00")
        response = self._overview()
        self.assertEqual(response.data["kpis"]["doctor_earning"], "4.00")
        self.assertEqual(response.data["diagnostics"]["doctor_earning"], "4.00")

    def test_doctors_list_is_paginated(self):
        encounter, _, _ = self._encounter()
        self._complete(encounter)
        response = self.client.get("/api/superadmin/doctor-performance/doctors/", {"period": "all", "page_size": 1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["page_size"], 1)
        self.assertGreaterEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)
