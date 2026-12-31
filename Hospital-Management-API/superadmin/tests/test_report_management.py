"""Super Admin test execution and report monitoring APIs."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from clinic.models import Clinic
from consultations_core.models.consultation import Consultation
from consultations_core.services.encounter_service import EncounterService
from diagnostics_engine.domain.reports.active_report import active_reports_queryset
from diagnostics_engine.models import (
    DiagnosticCategory,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticOrderTestLine,
    DiagnosticServiceMaster,
)
from diagnostics_engine.models.choices import OrderLineType, OrderStatus, ReportLifecycleStatus, ReportStorageMode
from diagnostics_engine.models.reports import DiagnosticReportArtifact, DiagnosticTestReport, ReportArtifactType
from doctor.models import doctor as Doctor
from labs.choices.auth import LabType, RegistrationStatus
from labs.choices.tracking import DeliveryStatus
from labs.choices.workflow import LabAssignmentStatus, TestExecutionStatus, TestExecutionType
from labs.models import LabAddress, LabBranch, LabOrganization
from labs.models.lab_tracking import LabReportDeliveryLog
from labs.models.lab_workflow import LabOrderAssignment, LabOrderTestExecution
from patient_account.models import PatientAccount, PatientProfile


CLINICAL_KEYS = {
    "structured_result",
    "report_file",
    "file_url",
    "download_url",
    "storage_key",
    "storage_path",
    "metadata",
    "diagnosis",
    "ai_payload",
    "clinical_notes",
}
NOT_RECORDED = "Not recorded"


def _walk_keys(payload):
    if isinstance(payload, dict):
        for key, value in payload.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(payload, list):
        for item in payload:
            yield from _walk_keys(item)


class SuperAdminReportManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000911", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        self.clinic = Clinic.objects.create(
            name="Report Clinic",
            contact_number_primary="9876543210",
            email_address="reportclinic@example.com",
            registration_number="REG-RPT-1",
        )
        self.doctor_user = User.objects.create_user(
            username="9000000912",
            password="testpass123",
            first_name="Asha",
            last_name="Rao",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        self.doctor_user.groups.add(group)
        self.doctor = Doctor.objects.create(user=self.doctor_user, primary_specialization="General")
        self.doctor.clinics.add(self.clinic)
        self.org, self.branch = self._lab("Report Lab", "Andheri", "400001")
        self.other_org, self.other_branch = self._lab("West Report", "Bandra", "400050")
        self.category = DiagnosticCategory.objects.create(name="Haematology", code=f"C-{uuid.uuid4().hex[:6]}")
        self.cbc = DiagnosticServiceMaster.objects.create(
            code=f"cbc_{uuid.uuid4().hex[:6]}",
            name="CBC",
            category=self.category,
            tat_hours_default=24,
        )

    def _auth(self, user: User) -> None:
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _lab(self, name, branch_name, pincode):
        org = LabOrganization.objects.create(
            organization_name=name,
            display_name=name,
            organization_code=f"ORG-{uuid.uuid4().hex[:8]}",
            slug=f"{name.lower().replace(' ', '-')}-{uuid.uuid4().hex[:8]}",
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
            branch_name=branch_name,
            branch_code=f"BR-{uuid.uuid4().hex[:8]}",
            is_active=True,
            is_active_for_orders=True,
            report_delivery_hours=24,
            walk_in_collection_available=True,
            home_collection_available=True,
        )
        LabAddress.objects.create(
            branch=branch,
            address_line_1="1 Test St",
            city="Mumbai",
            state="Maharashtra",
            pincode=pincode,
        )
        return org, branch

    def _patient(self, phone, first_name="Riya", last_name="Shah"):
        user = User.objects.create_user(username=phone, password="testpass123", first_name=first_name, last_name=last_name)
        group, _ = Group.objects.get_or_create(name="patient")
        user.groups.add(group)
        account = PatientAccount.objects.create(user=user)
        account.clinics.add(self.clinic)
        profile = PatientProfile.objects.create(
            account=account,
            first_name=first_name,
            last_name=last_name,
            relation="self",
            gender="female",
            date_of_birth=date(1994, 6, 15),
        )
        return account, profile

    def _order(self, profile, *, branch=None):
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
            branch=branch or self.branch,
            sample_collection_mode="home",
            status=OrderStatus.CREATED,
            total_amount_snapshot=Decimal("150.00"),
            final_amount=Decimal("150.00"),
            source="emr",
        )
        item = DiagnosticOrderItem.objects.create(
            order=order,
            line_type=OrderLineType.TEST,
            service=self.cbc,
            name_snapshot=self.cbc.name,
            price_snapshot=Decimal("75.00"),
            metadata_snapshot={},
        )
        line = DiagnosticOrderTestLine.objects.create(order=order, order_item=item, service=self.cbc)
        return order, line

    def _assignment(self, order, branch):
        return LabOrderAssignment.objects.create(
            diagnostic_order=order,
            lab_branch=branch,
            status=LabAssignmentStatus.ACCEPTED,
            accepted_at=timezone.now(),
        )

    def _execution(self, assignment, line, branch):
        return LabOrderTestExecution.objects.create(
            assignment=assignment,
            test_line=line,
            lab_branch=branch,
            execution_status=TestExecutionStatus.PENDING,
            execution_type=TestExecutionType.BRANCH_VISIT,
        )

    def _report(self, line, *, status=ReportLifecycleStatus.READY, delivery_status=DeliveryStatus.PENDING, revision_number=1, supersedes=None):
        return DiagnosticTestReport.objects.create(
            order_test_line=line,
            storage_mode=ReportStorageMode.FILE,
            status=status,
            delivery_status=delivery_status,
            revision_number=revision_number,
            supersedes=supersedes,
            structured_result={"hb": 12.1},
        )

    def _artifact(self, report):
        pdf = SimpleUploadedFile("report.pdf", b"%PDF-1.4", content_type="application/pdf")
        return DiagnosticReportArtifact.objects.create(
            report=report,
            file=pdf,
            artifact_type=ReportArtifactType.PDF,
            is_primary=True,
            is_active=True,
            original_filename="report.pdf",
        )

    def _seed(self):
        _, pending_profile = self._patient("9811100911")
        pending_order, pending_line = self._order(pending_profile)
        pending_assignment = self._assignment(pending_order, self.branch)
        pending_execution = self._execution(pending_assignment, pending_line, self.branch)

        _, ready_profile = self._patient("9811100912")
        ready_order, ready_line = self._order(ready_profile)
        ready_assignment = self._assignment(ready_order, self.branch)
        ready_execution = self._execution(ready_assignment, ready_line, self.branch)
        ready_report = self._report(ready_line, status=ReportLifecycleStatus.READY, delivery_status=DeliveryStatus.PENDING)
        ready_artifact = self._artifact(ready_report)

        _, delivered_profile = self._patient("9811100913")
        delivered_order, delivered_line = self._order(delivered_profile)
        delivered_assignment = self._assignment(delivered_order, self.other_branch)
        delivered_execution = self._execution(delivered_assignment, delivered_line, self.other_branch)
        delivered_report = self._report(
            delivered_line,
            status=ReportLifecycleStatus.DELIVERED,
            delivery_status=DeliveryStatus.DELIVERED,
        )
        self._artifact(delivered_report)
        delivered_log = LabReportDeliveryLog.objects.create(
            diagnostic_test_report=delivered_report,
            delivery_channel="whatsapp",
            recipient="9811100913",
            delivery_status=DeliveryStatus.DELIVERED,
            sent_at=timezone.now(),
            delivered_at=timezone.now(),
            metadata={"provider": "secret"},
        )

        _, superseded_profile = self._patient("9811100914")
        superseded_order, superseded_line = self._order(superseded_profile)
        superseded_assignment = self._assignment(superseded_order, self.branch)
        self._execution(superseded_assignment, superseded_line, self.branch)
        old_report = self._report(superseded_line, status=ReportLifecycleStatus.READY, revision_number=1)
        new_report = self._report(
            superseded_line,
            status=ReportLifecycleStatus.READY,
            delivery_status=DeliveryStatus.SENT,
            revision_number=2,
            supersedes=old_report,
        )
        self._artifact(new_report)

        _, missing_artifact_profile = self._patient("9811100915")
        missing_order, missing_line = self._order(missing_artifact_profile)
        missing_assignment = self._assignment(missing_order, self.branch)
        self._execution(missing_assignment, missing_line, self.branch)
        missing_artifact_report = self._report(missing_line, status=ReportLifecycleStatus.READY)

        _, failed_profile = self._patient("9811100916")
        failed_order, failed_line = self._order(failed_profile)
        failed_assignment = self._assignment(failed_order, self.other_branch)
        self._execution(failed_assignment, failed_line, self.other_branch)
        failed_report = self._report(
            failed_line,
            status=ReportLifecycleStatus.READY,
            delivery_status=DeliveryStatus.FAILED,
        )
        self._artifact(failed_report)
        failed_log = LabReportDeliveryLog.objects.create(
            diagnostic_test_report=failed_report,
            delivery_channel="sms",
            recipient="9811100916",
            delivery_status=DeliveryStatus.FAILED,
            failure_reason="",
            metadata={"error": "hidden"},
        )

        _, timestamp_profile = self._patient("9811100917")
        timestamp_order, timestamp_line = self._order(timestamp_profile)
        timestamp_assignment = self._assignment(timestamp_order, self.branch)
        self._execution(timestamp_assignment, timestamp_line, self.branch)
        timestamp_report = self._report(timestamp_line, status=ReportLifecycleStatus.READY)
        self._artifact(timestamp_report)
        DiagnosticTestReport.objects.filter(pk=timestamp_report.pk).update(ready_at=None)
        timestamp_report.refresh_from_db()

        _, log_timestamp_profile = self._patient("9811100918")
        log_order, log_line = self._order(log_timestamp_profile)
        log_assignment = self._assignment(log_order, self.branch)
        self._execution(log_assignment, log_line, self.branch)
        log_report = self._report(log_line, status=ReportLifecycleStatus.DELIVERED, delivery_status=DeliveryStatus.SENT)
        self._artifact(log_report)
        missing_delivered_log = LabReportDeliveryLog.objects.create(
            diagnostic_test_report=log_report,
            delivery_channel="email",
            recipient="9811100918",
            delivery_status=DeliveryStatus.DELIVERED,
            sent_at=timezone.now(),
            delivered_at=None,
        )

        _, line_only_profile = self._patient("9811100919")
        line_only_order, line_only_line = self._order(line_only_profile)
        self._assignment(line_only_order, self.branch)

        return {
            "pending_execution": pending_execution,
            "pending_line": pending_line,
            "ready_execution": ready_execution,
            "ready_report": ready_report,
            "ready_artifact": ready_artifact,
            "delivered_report": delivered_report,
            "delivered_log": delivered_log,
            "old_report": old_report,
            "new_report": new_report,
            "missing_artifact_report": missing_artifact_report,
            "failed_report": failed_report,
            "failed_log": failed_log,
            "timestamp_report": timestamp_report,
            "missing_delivered_log": missing_delivered_log,
            "line_only_line": line_only_line,
        }

    def test_execution_counts_use_lab_order_test_execution_not_test_lines(self):
        self._seed()
        overview = self.client.get("/api/superadmin/reports/overview/")
        self.assertEqual(overview.status_code, status.HTTP_200_OK)
        self.assertEqual(
            overview.data["total_executions"],
            LabOrderTestExecution.objects.filter(is_deleted=False).count(),
        )
        self.assertNotEqual(overview.data["total_executions"], DiagnosticOrderTestLine.objects.count())
        self.assertEqual(overview.data["pending_executions"], LabOrderTestExecution.objects.filter(is_deleted=False, execution_status=TestExecutionStatus.PENDING).count())
        self.assertEqual(overview.data["count_sources"]["total_executions"], "LabOrderTestExecution")
        self.assertEqual(overview.data["date_fields"]["executions"], "created_at")

    def test_report_counts_use_active_heads_and_ignore_superseded(self):
        seeded = self._seed()
        overview = self.client.get("/api/superadmin/reports/overview/")
        self.assertEqual(overview.data["active_reports"], active_reports_queryset().count())
        self.assertEqual(
            overview.data["reports_ready"],
            active_reports_queryset().filter(status=ReportLifecycleStatus.READY).count(),
        )
        listing = self.client.get("/api/superadmin/reports/", {"page_size": 100})
        ids = {row["id"] for row in listing.data["results"]}
        self.assertIn(str(seeded["new_report"].id), ids)
        self.assertNotIn(str(seeded["old_report"].id), ids)
        self.assertEqual(overview.data["count_sources"]["active_reports"], "DiagnosticTestReport active head")

    def test_status_dimensions_stay_separate(self):
        seeded = self._seed()
        overview = self.client.get("/api/superadmin/reports/overview/")
        self.assertEqual(
            overview.data["report_delivery_pending"],
            active_reports_queryset().filter(delivery_status=DeliveryStatus.PENDING).count(),
        )
        self.assertEqual(
            overview.data["delivery_log_status_counts"][DeliveryStatus.DELIVERED],
            LabReportDeliveryLog.objects.filter(is_deleted=False, delivery_status=DeliveryStatus.DELIVERED).count(),
        )
        detail = self.client.get(f"/api/superadmin/reports/{seeded['ready_report'].id}/")
        self.assertEqual(detail.data["status"], ReportLifecycleStatus.READY)
        self.assertEqual(detail.data["delivery_status"], DeliveryStatus.PENDING)
        self.assertEqual(detail.data["execution_status"], TestExecutionStatus.PENDING)
        self.assertNotEqual(detail.data["status"], detail.data["delivery_status"])

    def test_missing_timestamps_failure_reason_and_recipient_masking(self):
        seeded = self._seed()
        execution = self.client.get(f"/api/superadmin/reports/executions/{seeded['pending_execution'].id}/")
        self.assertEqual(execution.status_code, status.HTTP_200_OK)
        self.assertEqual(execution.data["accepted_at"], NOT_RECORDED)
        self.assertEqual(execution.data["completed_at"], NOT_RECORDED)
        self.assertEqual(execution.data["patient_phone"], "98XXXX0911")
        failed = self.client.get("/api/superadmin/reports/deliveries/", {"status": "FAILED", "page_size": 50})
        failed_row = next(row for row in failed.data["results"] if row["id"] == str(seeded["failed_log"].id))
        self.assertEqual(failed_row["failure_reason"], NOT_RECORDED)
        self.assertEqual(failed_row["recipient"], "98XXXX0916")
        delivered = self.client.get(f"/api/superadmin/reports/{seeded['delivered_report'].id}/")
        self.assertEqual(delivered.data["deliveries"][0]["recipient"], "98XXXX0913")

    def test_ready_without_primary_artifact_appears_in_exceptions(self):
        seeded = self._seed()
        exceptions = self.client.get(
            "/api/superadmin/reports/exceptions/",
            {"queue": "ready_without_primary_artifact", "page_size": 50},
        )
        ids = {row["id"] for row in exceptions.data["results"]}
        self.assertIn(str(seeded["missing_artifact_report"].id), ids)
        self.assertNotIn(str(seeded["ready_report"].id), ids)
        missing_report = self.client.get(
            "/api/superadmin/reports/exceptions/",
            {"queue": "execution_without_report", "page_size": 50},
        )
        self.assertIn(str(seeded["pending_execution"].id), {row["id"] for row in missing_report.data["results"]})
        timestamps = self.client.get(
            "/api/superadmin/reports/exceptions/",
            {"queue": "missing_timestamps", "page_size": 50},
        )
        timestamp_ids = {row["id"] for row in timestamps.data["results"]}
        self.assertIn(str(seeded["timestamp_report"].id), timestamp_ids)
        self.assertIn(str(seeded["missing_delivered_log"].id), timestamp_ids)
        failed = self.client.get("/api/superadmin/reports/exceptions/", {"queue": "failed_delivery", "page_size": 50})
        failed_ids = {row["id"] for row in failed.data["results"]}
        self.assertIn(str(seeded["failed_report"].id), failed_ids)
        self.assertIn(str(seeded["failed_log"].id), failed_ids)

    def test_tenant_wide_totals_filters_and_pagination(self):
        self._seed()
        overview = self.client.get("/api/superadmin/reports/overview/")
        executions = self.client.get("/api/superadmin/reports/executions/", {"page_size": 100})
        reports = self.client.get("/api/superadmin/reports/", {"page_size": 100})
        deliveries = self.client.get("/api/superadmin/reports/deliveries/", {"page_size": 100})
        self.assertEqual(overview.data["total_executions"], executions.data["count"])
        self.assertEqual(overview.data["active_reports"], reports.data["count"])
        self.assertEqual(overview.data["delivery_logs"], deliveries.data["count"])
        lab_rows = self.client.get("/api/superadmin/reports/executions/", {"lab": str(self.org.id), "page_size": 100})
        other_rows = self.client.get("/api/superadmin/reports/executions/", {"lab": str(self.other_org.id), "page_size": 100})
        self.assertEqual(lab_rows.data["count"] + other_rows.data["count"], executions.data["count"])
        page = self.client.get("/api/superadmin/reports/", {"page": 1, "page_size": 2})
        self.assertEqual(len(page.data["results"]), 2)
        self.assertGreaterEqual(page.data["count"], 2)
        search = self.client.get("/api/superadmin/reports/executions/", {"search": "CBC", "page_size": 50})
        self.assertGreaterEqual(search.data["count"], 1)

    def test_permissions_clinical_exclusion_get_only_and_non_mutation(self):
        seeded = self._seed()
        before_execution = list(
            LabOrderTestExecution.objects.filter(is_deleted=False).values_list("id", "execution_status", "updated_at")
        )
        before_reports = list(
            DiagnosticTestReport.objects.values_list("id", "status", "delivery_status", "updated_at", "deleted_at")
        )
        before_artifacts = DiagnosticReportArtifact.objects.count()
        before_logs = list(LabReportDeliveryLog.objects.values_list("id", "delivery_status", "updated_at"))

        overview = self.client.get("/api/superadmin/reports/overview/")
        executions = self.client.get("/api/superadmin/reports/executions/", {"page_size": 50})
        execution_detail = self.client.get(f"/api/superadmin/reports/executions/{seeded['ready_execution'].id}/")
        reports = self.client.get("/api/superadmin/reports/", {"page_size": 50})
        report_detail = self.client.get(f"/api/superadmin/reports/{seeded['ready_report'].id}/")
        deliveries = self.client.get("/api/superadmin/reports/deliveries/", {"page_size": 50})
        exceptions = self.client.get("/api/superadmin/reports/exceptions/")
        for payload in (
            overview.data,
            executions.data,
            execution_detail.data,
            reports.data,
            report_detail.data,
            deliveries.data,
            exceptions.data,
        ):
            self.assertTrue(CLINICAL_KEYS.isdisjoint(set(_walk_keys(payload))))
        self.assertTrue(report_detail.data["has_usable_primary_artifact"])
        self.assertEqual(report_detail.data["primary_artifact_filename"], "report.pdf")

        posted = self.client.post("/api/superadmin/reports/overview/", {}, format="json")
        self.assertEqual(posted.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        after_execution = list(
            LabOrderTestExecution.objects.filter(is_deleted=False).values_list("id", "execution_status", "updated_at")
        )
        after_reports = list(
            DiagnosticTestReport.objects.values_list("id", "status", "delivery_status", "updated_at", "deleted_at")
        )
        self.assertEqual(before_execution, after_execution)
        self.assertEqual(before_reports, after_reports)
        self.assertEqual(before_artifacts, DiagnosticReportArtifact.objects.count())
        self.assertEqual(before_logs, list(LabReportDeliveryLog.objects.values_list("id", "delivery_status", "updated_at")))

        permission = Permission.objects.get(
            content_type__app_label="diagnostics_engine",
            codename="view_diagnosticreport",
        )
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)
        denied = self.client.get("/api/superadmin/reports/overview/")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        doctor = User.objects.create_user(username="9000000918", password="testpass123", is_active=True, is_staff=True)
        group, _ = Group.objects.get_or_create(name="doctor")
        doctor.groups.add(group)
        self._auth(doctor)
        forbidden = self.client.get("/api/superadmin/reports/overview/")
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        admin, _ = ensure_super_admin(phone="9000000911", first_name="Super", last_name="Admin")
        self._auth(admin)
        implemented = self.client.get("/api/superadmin/modules/reports/")
        self.assertEqual(implemented.status_code, status.HTTP_200_OK)
        self.assertEqual(implemented.data["status"], "implemented")
        dashboard = self.client.get("/api/superadmin/overview/")
        queues = {item["key"]: item for item in dashboard.data["queues"]}
        self.assertEqual(queues["reports"]["status"], "connected")
        self.assertIsInstance(queues["reports"]["value"], int)
