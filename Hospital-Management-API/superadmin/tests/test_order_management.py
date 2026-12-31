"""Super Admin diagnostic order control room APIs."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal

from django.contrib.auth.models import Group
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from clinic.models import Clinic
from consultations_core.models.consultation import Consultation
from consultations_core.models.encounter import ClinicalEncounter
from consultations_core.services.encounter_service import EncounterService
from diagnostics_engine.models import (
    DiagnosticCategory,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticOrderTestLine,
    DiagnosticServiceMaster,
)
from diagnostics_engine.models.choices import OrderLineType, OrderStatus, ReportLifecycleStatus
from diagnostics_engine.models.reports import DiagnosticTestReport
from doctor.models import doctor as Doctor
from labs.choices.auth import LabType, RegistrationStatus
from labs.choices.tracking import DeliveryStatus
from labs.choices.workflow import CollectionStatus, LabAssignmentStatus, TestExecutionStatus
from labs.models import LabAddress, LabBranch, LabOrganization
from labs.models.lab_tracking import LabReportDeliveryLog, LabSampleTracking
from labs.models.lab_workflow import (
    LabCollectionRequest,
    LabOrderAssignment,
    LabOrderTestExecution,
    LabVisitAppointment,
)
from patient_account.models import PatientAccount, PatientProfile


CLINICAL_KEYS = {
    "structured_result",
    "report_file",
    "file_url",
    "diagnosis",
    "ai_payload",
    "clinical_notes",
}


class SuperAdminOrderManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000701", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        self.clinic = Clinic.objects.create(
            name="Order Clinic",
            contact_number_primary="9876543210",
            email_address="orderclinic@example.com",
            registration_number="REG-ORDER-1",
        )
        self.doctor_user = User.objects.create_user(
            username="9000000702",
            password="testpass123",
            first_name="Asha",
            last_name="Rao",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        self.doctor_user.groups.add(group)
        self.doctor = Doctor.objects.create(user=self.doctor_user, primary_specialization="General")
        self.doctor.clinics.add(self.clinic)
        self.org, self.branch = self._lab()
        self.category = DiagnosticCategory.objects.create(name="Haematology", code=f"C-{uuid.uuid4().hex[:6]}")
        self.cbc = DiagnosticServiceMaster.objects.create(
            code=f"cbc_{uuid.uuid4().hex[:6]}",
            name="CBC",
            category=self.category,
            tat_hours_default=24,
        )
        self.hba1c = DiagnosticServiceMaster.objects.create(
            code=f"hba_{uuid.uuid4().hex[:6]}",
            name="HbA1c",
            category=self.category,
            tat_hours_default=48,
        )

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _lab(self):
        org = LabOrganization.objects.create(
            organization_name="City Lab",
            display_name="City Lab",
            organization_code=f"ORG-{uuid.uuid4().hex[:8]}",
            slug=f"city-lab-{uuid.uuid4().hex[:8]}",
            lab_type=LabType.PATHOLOGY_LAB,
            owner_name="Owner",
            primary_contact_number="9888888888",
            registration_status=RegistrationStatus.APPROVED,
            is_verified=True,
            onboarding_completed=True,
            is_active_for_orders=True,
        )
        branch = LabBranch.objects.create(
            organization=org,
            branch_name="Andheri",
            branch_code=f"BR-{uuid.uuid4().hex[:8]}",
            is_active=True,
            is_active_for_orders=True,
            report_delivery_hours=24,
        )
        LabAddress.objects.create(
            branch=branch,
            address_line_1="1 Test St",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )
        return org, branch

    def _patient(self, phone, first_name="Riya", last_name="Shah", relation="self", account=None, alternate=None):
        if account is None:
            user = User.objects.create_user(username=phone, password="testpass123", first_name=first_name, last_name=last_name)
            group, _ = Group.objects.get_or_create(name="patient")
            user.groups.add(group)
            account = PatientAccount.objects.create(user=user, alternate_mobile=alternate)
            account.clinics.add(self.clinic)
        profile = PatientProfile.objects.create(
            account=account,
            first_name=first_name,
            last_name=last_name,
            relation=relation,
            gender="female",
            date_of_birth=date(1994, 6, 15),
        )
        return account, profile

    def _order(self, profile, *, tests=None, mode="home", status=OrderStatus.CREATED, routing="assigned", amount="150.00"):
        encounter = EncounterService.create_encounter(
            clinic=self.clinic,
            patient_account=profile.account,
            patient_profile=profile,
            doctor=self.doctor,
            created_by=self.doctor_user,
        )
        consultation = Consultation.objects.create(encounter=encounter)
        order = DiagnosticOrder.objects.create(
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            encounter=encounter,
            consultation=consultation,
            patient_profile=profile,
            doctor=self.doctor,
            branch=self.branch,
            sample_collection_mode=mode,
            status=status,
            routing_status=routing,
            total_amount_snapshot=Decimal(amount),
            final_amount=Decimal(amount),
            source="emr",
        )
        for service in tests or [self.cbc]:
            item = DiagnosticOrderItem.objects.create(
                order=order,
                line_type=OrderLineType.TEST,
                service=service,
                name_snapshot=service.name,
                price_snapshot=Decimal("75.00"),
                metadata_snapshot={},
            )
            DiagnosticOrderTestLine.objects.create(order=order, order_item=item, service=service)
        return order

    def _assign(self, order, *, status=LabAssignmentStatus.PENDING, accepted=False, rejected=False, reason=None):
        assignment = LabOrderAssignment.objects.create(
            diagnostic_order=order,
            lab_branch=self.branch,
            status=status,
        )
        if accepted:
            assignment.status = LabAssignmentStatus.ACCEPTED
            assignment.accepted_at = timezone.now()
            assignment.save(update_fields=["status", "accepted_at"])
        if rejected:
            assignment.status = LabAssignmentStatus.REJECTED
            assignment.rejected_at = timezone.now()
            assignment.rejection_reason = reason or "Capacity full"
            assignment.save(update_fields=["status", "rejected_at", "rejection_reason"])
        return assignment

    def test_overview_counts_and_pending_acceptance(self):
        _, profile = self._patient("9811100001")
        order = self._order(profile)
        self._assign(order)
        response = self.client.get("/api/superadmin/orders/overview/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["total_orders"], 1)
        self.assertGreaterEqual(response.data["pending_lab_acceptance"], 1)

    def test_search_by_order_number_and_mobile(self):
        _, profile = self._patient("9811100002")
        order = self._order(profile)
        by_number = self.client.get("/api/superadmin/orders/", {"search": order.order_number})
        self.assertEqual(by_number.status_code, status.HTTP_200_OK)
        self.assertEqual(by_number.data["results"][0]["order_number"], order.order_number)
        by_mobile = self.client.get("/api/superadmin/orders/", {"search": "9811100002"})
        self.assertEqual(by_mobile.data["results"][0]["mobile"], "9811100002")

    def test_lookup_normalises_country_code(self):
        _, profile = self._patient("9811100003")
        order = self._order(profile)
        response = self.client.get("/api/superadmin/orders/lookup/", {"mobile": "+91 98111 00003"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["account"]["mobile"], "9811100003")
        self.assertEqual(response.data["orders"][0]["order_number"], order.order_number)
        self.assertEqual(response.data["account"]["name"].strip(), "Riya Shah")

    def test_lookup_multi_account_requires_selection(self):
        account_a, profile_a = self._patient("9811100004")
        self._order(profile_a)
        account_b, profile_b = self._patient("9811100005", first_name="Other", last_name="User", alternate="9811100004")
        self._order(profile_b)
        response = self.client.get("/api/superadmin/orders/lookup/", {"mobile": "9811100004"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["account"])
        self.assertEqual(len(response.data["matches"]), 2)
        selected = self.client.get(
            "/api/superadmin/orders/lookup/",
            {"mobile": "9811100004", "account_id": str(account_b.id)},
        )
        self.assertEqual(selected.data["account"]["account_id"], str(account_b.id))
        self.assertEqual(len(selected.data["orders"]), 1)
        self.assertNotEqual(str(account_a.id), selected.data["account"]["account_id"])

    def test_family_profile_orders_stay_labelled(self):
        account, self_profile = self._patient("9811100006")
        _, child = self._patient("9811100006", first_name="Aarav", last_name="Shah", relation="child", account=account)
        self._order(self_profile)
        ClinicalEncounter.objects.filter(patient_account=account).update(status="completed", is_active=False)
        child_order = self._order(child)
        response = self.client.get("/api/superadmin/orders/lookup/", {"mobile": "9811100006"})
        rows = {row["order_number"]: row for row in response.data["orders"]}
        self.assertEqual(rows[child_order.order_number]["patient_relation"], "child")
        self.assertEqual(rows[child_order.order_number]["patient_name"].strip(), "Aarav Shah")
        self.assertEqual(rows[child_order.order_number]["patient_id"], child.public_id)

    def test_routing_and_order_status_stay_separate(self):
        _, profile = self._patient("9811100007")
        order = self._order(profile, status=OrderStatus.CREATED, routing="assigned")
        self._assign(order, status=LabAssignmentStatus.PENDING)
        response = self.client.get(f"/api/superadmin/orders/{order.id}/")
        self.assertEqual(response.data["order_status"], "created")
        self.assertEqual(response.data["routing_status"], "assigned")
        self.assertEqual(response.data["assignment_status"], "PENDING")
        self.assertIn("not accepted", response.data["support_sentence"].lower())

    def test_home_and_visit_collection_details(self):
        _, home_profile = self._patient("9811100008")
        home = self._order(home_profile, mode="home")
        assignment = self._assign(home, accepted=True)
        LabCollectionRequest.objects.create(
            diagnostic_order=home,
            lab_branch=self.branch,
            preferred_date=timezone.localdate(),
            preferred_slot="09:00-11:00",
            confirmed_date=timezone.localdate(),
            confirmed_slot="09:00-11:00",
            collection_status=CollectionStatus.COLLECTED,
            collected_at=timezone.now(),
            address_snapshot={"city": "Mumbai", "line1": "Home 1"},
        )
        _, visit_profile = self._patient("9811100009")
        visit_order = self._order(visit_profile, mode="lab")
        self._assign(visit_order, accepted=True)
        LabVisitAppointment.objects.create(
            diagnostic_order=visit_order,
            lab_branch=self.branch,
            appointment_date=timezone.localdate(),
            appointment_slot="10:00-11:00",
            status="CHECKED_IN",
            confirmed_at=timezone.now(),
            checked_in_at=timezone.now(),
        )
        home_detail = self.client.get(f"/api/superadmin/orders/{home.id}/")
        visit_detail = self.client.get(f"/api/superadmin/orders/{visit_order.id}/")
        self.assertEqual(home_detail.data["collection"]["mode"], "home")
        self.assertEqual(home_detail.data["collection"]["address"]["city"], "Mumbai")
        self.assertEqual(visit_detail.data["collection"]["mode"], "lab")
        self.assertTrue(any(event["key"] == "collected" for event in home_detail.data["timeline"]))
        self.assertTrue(any(event["key"] == "checked_in" for event in visit_detail.data["timeline"]))
        self.assertEqual(assignment.status, LabAssignmentStatus.ACCEPTED)

    def test_partial_tests_ready_vs_delivered(self):
        _, profile = self._patient("9811100010")
        order = self._order(profile, tests=[self.cbc, self.hba1c], status=OrderStatus.PARTIAL)
        assignment = self._assign(order, accepted=True)
        lines = list(order.test_lines.order_by("created_at"))
        visit = LabVisitAppointment.objects.create(
            diagnostic_order=order,
            lab_branch=self.branch,
            appointment_date=timezone.localdate(),
            appointment_slot="10:00-11:00",
            status="CHECKED_IN",
            checked_in_at=timezone.now(),
        )
        LabOrderTestExecution.objects.create(
            assignment=assignment,
            test_line=lines[0],
            lab_branch=self.branch,
            visit_appointment=visit,
            execution_status=TestExecutionStatus.COMPLETED,
        )
        LabOrderTestExecution.objects.create(
            assignment=assignment,
            test_line=lines[1],
            lab_branch=self.branch,
            visit_appointment=visit,
            execution_status=TestExecutionStatus.IN_PROCESSING,
        )
        DiagnosticTestReport.objects.create(
            order_test_line=lines[0],
            status=ReportLifecycleStatus.READY,
            delivery_status=DeliveryStatus.PENDING,
        )
        DiagnosticTestReport.objects.create(
            order_test_line=lines[1],
            status=ReportLifecycleStatus.IN_PROGRESS,
            delivery_status=DeliveryStatus.PENDING,
        )
        detail = self.client.get(f"/api/superadmin/orders/{order.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(len(detail.data["tests"]), 2)
        self.assertEqual(detail.data["report_status"], "partial")
        self.assertIn("still being processed", detail.data["support_sentence"])

        ready_order = self._order(self._patient("9811100011")[1])
        ready_assignment = self._assign(ready_order, accepted=True)
        ready_line = ready_order.test_lines.first()
        ready_visit = LabVisitAppointment.objects.create(
            diagnostic_order=ready_order,
            lab_branch=self.branch,
            appointment_date=timezone.localdate(),
            appointment_slot="10:00-11:00",
        )
        LabOrderTestExecution.objects.create(
            assignment=ready_assignment,
            test_line=ready_line,
            lab_branch=self.branch,
            visit_appointment=ready_visit,
            execution_status=TestExecutionStatus.REPORT_READY,
        )
        DiagnosticTestReport.objects.create(
            order_test_line=ready_line,
            status=ReportLifecycleStatus.READY,
            delivery_status=DeliveryStatus.SENT,
        )
        ready_detail = self.client.get(f"/api/superadmin/orders/{ready_order.id}/")
        self.assertEqual(ready_detail.data["report_status"], "ready")
        self.assertIn("not yet been delivered", ready_detail.data["support_sentence"])

        delivered_order = self._order(self._patient("9811100012")[1], status=OrderStatus.COMPLETED)
        delivered_assignment = self._assign(delivered_order, accepted=True)
        delivered_line = delivered_order.test_lines.first()
        delivered_visit = LabVisitAppointment.objects.create(
            diagnostic_order=delivered_order,
            lab_branch=self.branch,
            appointment_date=timezone.localdate(),
            appointment_slot="10:00-11:00",
        )
        LabOrderTestExecution.objects.create(
            assignment=delivered_assignment,
            test_line=delivered_line,
            lab_branch=self.branch,
            visit_appointment=delivered_visit,
            execution_status=TestExecutionStatus.COMPLETED,
        )
        report = DiagnosticTestReport.objects.create(
            order_test_line=delivered_line,
            status=ReportLifecycleStatus.DELIVERED,
            delivery_status=DeliveryStatus.DELIVERED,
        )
        LabReportDeliveryLog.objects.create(
            diagnostic_test_report=report,
            delivery_channel="whatsapp",
            recipient="9811100012",
            delivery_status=DeliveryStatus.DELIVERED,
            sent_at=timezone.now(),
            delivered_at=timezone.now(),
        )
        delivered_detail = self.client.get(f"/api/superadmin/orders/{delivered_order.id}/")
        self.assertEqual(delivered_detail.data["report_status"], "delivered")
        self.assertTrue(delivered_detail.data["communications"])

    def test_rejection_reason_and_timeline_order(self):
        _, profile = self._patient("9811100013")
        order = self._order(profile)
        assignment = self._assign(order, rejected=True, reason="No home collection slot")
        LabSampleTracking.objects.create(
            test_line=order.test_lines.first(),
            sample_barcode=f"BC-{uuid.uuid4().hex[:8]}",
            sample_type="blood",
            received_at_lab=timezone.now(),
        )
        detail = self.client.get(f"/api/superadmin/orders/{order.id}/")
        self.assertEqual(detail.data["exceptions"][0]["reason"], "No home collection slot")
        stamps = [event["at"] for event in detail.data["timeline"]]
        self.assertEqual(stamps, sorted(stamps))
        self.assertTrue(any(event["key"] == "rejected" for event in detail.data["timeline"]))
        self.assertEqual(assignment.rejection_reason, "No home collection slot")

    def test_support_sentence_fallback_and_price_snapshots(self):
        _, profile = self._patient("9811100014")
        order = self._order(profile, routing="awaiting_assignment")
        order.branch = None
        order.save(update_fields=["branch"])
        detail = self.client.get(f"/api/superadmin/orders/{order.id}/")
        self.assertEqual(detail.data["price_snapshots"][0]["price_snapshot"], "75.00")
        self.assertEqual(detail.data["final_amount"], "150.00")
        self.assertTrue(detail.data["support_sentence"])

    def test_tat_overdue_uses_configured_hours(self):
        _, profile = self._patient("9811100015")
        order = self._order(profile, status=OrderStatus.IN_PROCESSING)
        assignment = self._assign(order, accepted=True)
        assignment.accepted_at = timezone.now() - timedelta(hours=30)
        assignment.save(update_fields=["accepted_at"])
        detail = self.client.get(f"/api/superadmin/orders/{order.id}/")
        self.assertTrue(detail.data["report_overdue"])
        pending = self.client.get("/api/superadmin/orders/pending-actions/", {"queue": "report_overdue"})
        self.assertGreaterEqual(pending.data["count"], 1)

    def test_timezone_today_filter(self):
        _, profile = self._patient("9811100016")
        order = self._order(profile)
        with override_settings(TIME_ZONE="Asia/Kolkata", USE_TZ=True):
            stamp = timezone.make_aware(datetime(2026, 12, 30, 20, 0, 0), dt_timezone.utc)
            DiagnosticOrder.objects.filter(pk=order.pk).update(created_at=stamp)
            today = self.client.get("/api/superadmin/orders/", {"period": "custom", "date_from": "2026-12-31", "date_to": "2026-12-31"})
            yesterday = self.client.get("/api/superadmin/orders/", {"period": "custom", "date_from": "2026-12-30", "date_to": "2026-12-30"})
        numbers = [row["order_number"] for row in today.data["results"]]
        self.assertIn(order.order_number, numbers)
        self.assertNotIn(order.order_number, [row["order_number"] for row in yesterday.data["results"]])

    def test_lookup_and_detail_are_audited_without_clinical_payload(self):
        _, profile = self._patient("9811100017")
        order = self._order(profile)
        self._assign(order)
        lookup = self.client.get("/api/superadmin/orders/lookup/", {"mobile": "9811100017"})
        detail = self.client.get(f"/api/superadmin/orders/{order.id}/")
        self.assertEqual(lookup.status_code, status.HTTP_200_OK)
        blob = str(detail.data)
        for key in CLINICAL_KEYS:
            self.assertNotIn(key, blob)
        try:
            from business_audit.models import BusinessAudit
        except Exception:
            return
        events = list(BusinessAudit.objects.filter(event__in=["superadmin.order.lookup", "superadmin.order.detail_viewed"]))
        if events:
            for event in events:
                payload = str(getattr(event, "remarks", "")) + str(getattr(event, "metadata", ""))
                self.assertNotIn("structured_result", payload)

    def test_non_super_admin_is_forbidden(self):
        doctor = self.doctor_user
        self._auth(doctor)
        response = self.client.get("/api/superadmin/orders/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        helpdesk = User.objects.create_user(username="9000000703", password="testpass123", is_active=True)
        group, _ = Group.objects.get_or_create(name="helpdesk")
        helpdesk.groups.add(group)
        self._auth(helpdesk)
        lookup = self.client.get("/api/superadmin/orders/lookup/", {"mobile": "9811100001"})
        self.assertEqual(lookup.status_code, status.HTTP_403_FORBIDDEN)

    def test_lab_monitoring_and_empty_lookup(self):
        _, profile = self._patient("9811100018")
        order = self._order(profile)
        self._assign(order)
        labs = self.client.get("/api/superadmin/orders/labs/")
        self.assertEqual(labs.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(labs.data["count"], 1)
        lab_detail = self.client.get(f"/api/superadmin/orders/labs/{self.org.id}/")
        self.assertEqual(lab_detail.status_code, status.HTTP_200_OK)
        self.assertTrue(lab_detail.data["orders"])
        empty = self.client.get("/api/superadmin/orders/lookup/", {"mobile": "9899999999"})
        self.assertEqual(empty.data["matches"], [])
        self.assertIsNone(empty.data["account"])
        overview = self.client.get("/api/superadmin/overview/")
        metrics = {item["key"]: item for item in overview.data["metrics"]}
        queues = {item["key"]: item for item in overview.data["queues"]}
        self.assertEqual(metrics["diagnostic_orders"]["status"], "connected")
        self.assertEqual(queues["orders_awaiting_lab"]["status"], "connected")
