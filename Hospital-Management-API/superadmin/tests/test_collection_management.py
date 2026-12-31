"""Super Admin sample collection monitoring APIs."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from clinic.models import Clinic
from consultations_core.models.consultation import Consultation
from consultations_core.services.encounter_service import EncounterService
from diagnostics_engine.models import (
    DiagnosticCategory,
    DiagnosticOrder,
    DiagnosticOrderItem,
    DiagnosticOrderTestLine,
    DiagnosticServiceMaster,
)
from diagnostics_engine.models.choices import OrderLineType, OrderStatus
from doctor.models import doctor as Doctor
from labs.choices.auth import LabType, RegistrationStatus
from labs.choices.tracking import SampleStatus
from labs.choices.workflow import (
    AppointmentStatus,
    CollectionStatus,
    LabAssignmentStatus,
    TestExecutionStatus,
    TestExecutionType,
)
from labs.models import LabAddress, LabBranch, LabOrganization
from labs.models.lab_tracking import LabSampleTracking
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
NOT_RECORDED = "Not recorded"


def _walk_keys(payload):
    if isinstance(payload, dict):
        for key, value in payload.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(payload, list):
        for item in payload:
            yield from _walk_keys(item)


class SuperAdminCollectionManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000901", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        self.clinic = Clinic.objects.create(
            name="Collection Clinic",
            contact_number_primary="9876543210",
            email_address="collectionclinic@example.com",
            registration_number="REG-COL-1",
        )
        self.doctor_user = User.objects.create_user(
            username="9000000902",
            password="testpass123",
            first_name="Asha",
            last_name="Rao",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        self.doctor_user.groups.add(group)
        self.doctor = Doctor.objects.create(user=self.doctor_user, primary_specialization="General")
        self.doctor.clinics.add(self.clinic)
        self.org, self.branch = self._lab("Collect Lab", "Andheri", "400001")
        self.other_org, self.other_branch = self._lab("West Collect", "Bandra", "400050")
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

    def _order(self, profile, *, mode="home", branch=None):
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
            sample_collection_mode=mode,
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

    def _assignment(self, order, branch, *, status=LabAssignmentStatus.ACCEPTED):
        assignment = LabOrderAssignment.objects.create(
            diagnostic_order=order,
            lab_branch=branch,
            status=status,
            accepted_at=timezone.now() if status == LabAssignmentStatus.ACCEPTED else None,
        )
        return assignment

    def _collection(self, order, branch, *, collection_status=CollectionStatus.COLLECTED, preferred_date=None, **kwargs):
        defaults = {
            "preferred_date": preferred_date or timezone.localdate(),
            "preferred_slot": "08:00-10:00",
            "collection_status": collection_status,
            "address_snapshot": {"line1": "12 Test Road"},
        }
        defaults.update(kwargs)
        return LabCollectionRequest.objects.create(diagnostic_order=order, lab_branch=branch, **defaults)

    def _visit(self, order, branch, *, visit_status=AppointmentStatus.CHECKED_IN, appointment_date=None, **kwargs):
        defaults = {
            "appointment_date": appointment_date or timezone.localdate(),
            "appointment_slot": "10:00-11:00",
            "status": visit_status,
        }
        defaults.update(kwargs)
        return LabVisitAppointment.objects.create(diagnostic_order=order, lab_branch=branch, **defaults)

    def _seed(self):
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)
        _, collected_profile = self._patient("9811100901")
        collected_order, collected_line = self._order(collected_profile, mode="home")
        collected_assignment = self._assignment(collected_order, self.branch)
        collected = self._collection(
            collected_order,
            self.branch,
            collection_status=CollectionStatus.COLLECTED,
            assigned_at=timezone.now(),
            in_progress_at=timezone.now(),
            collected_at=timezone.now(),
        )
        LabOrderTestExecution.objects.create(
            assignment=collected_assignment,
            test_line=collected_line,
            lab_branch=self.branch,
            collection_request=collected,
            execution_status=TestExecutionStatus.PENDING,
            execution_type=TestExecutionType.HOME_COLLECTION,
        )

        _, pending_profile = self._patient("9811100902")
        pending_order, _ = self._order(pending_profile, mode="home")
        self._assignment(pending_order, self.branch)
        pending = self._collection(
            pending_order,
            self.branch,
            collection_status=CollectionStatus.PENDING,
            preferred_date=yesterday,
        )

        _, failed_profile = self._patient("9811100903")
        failed_order, _ = self._order(failed_profile, mode="home")
        self._assignment(failed_order, self.other_branch)
        failed = self._collection(
            failed_order,
            self.other_branch,
            collection_status=CollectionStatus.FAILED,
            failed_at=timezone.now(),
            metadata={"failure_reason": "No response"},
        )

        _, visit_profile = self._patient("9811100904")
        visit_order, visit_line = self._order(visit_profile, mode="lab")
        visit_assignment = self._assignment(visit_order, self.branch)
        visit = self._visit(
            visit_order,
            self.branch,
            visit_status=AppointmentStatus.CHECKED_IN,
            checked_in_at=timezone.now(),
        )
        LabOrderTestExecution.objects.create(
            assignment=visit_assignment,
            test_line=visit_line,
            lab_branch=self.branch,
            visit_appointment=visit,
            execution_status=TestExecutionStatus.PENDING,
            execution_type=TestExecutionType.BRANCH_VISIT,
        )

        _, noshow_profile = self._patient("9811100905")
        noshow_order, _ = self._order(noshow_profile, mode="lab")
        self._assignment(noshow_order, self.other_branch)
        noshow = self._visit(
            noshow_order,
            self.other_branch,
            visit_status=AppointmentStatus.NO_SHOW,
            no_show_at=timezone.now(),
            metadata={"no_show_reason": "Patient unavailable"},
        )

        _, delayed_visit_profile = self._patient("9811100906")
        delayed_visit_order, _ = self._order(delayed_visit_profile, mode="lab")
        self._assignment(delayed_visit_order, self.branch)
        delayed_visit = self._visit(
            delayed_visit_order,
            self.branch,
            visit_status=AppointmentStatus.PENDING,
            appointment_date=yesterday,
        )

        _, unaccepted_profile = self._patient("9811100907")
        unaccepted_order, _ = self._order(unaccepted_profile, mode="home")
        self._assignment(unaccepted_order, self.branch, status=LabAssignmentStatus.PENDING)

        _, missing_profile = self._patient("9811100908")
        missing_order, _ = self._order(missing_profile, mode="home")
        self._assignment(missing_order, self.branch)
        missing = self._collection(
            missing_order,
            self.branch,
            collection_status=CollectionStatus.COLLECTED,
            collected_at=None,
        )

        _, orphan_profile = self._patient("9811100909")
        orphan_order, _ = self._order(orphan_profile, mode="home")
        self._assignment(orphan_order, self.branch)

        return {
            "collected": collected,
            "pending": pending,
            "failed": failed,
            "visit": visit,
            "noshow": noshow,
            "delayed_visit": delayed_visit,
            "missing": missing,
            "orphan_order": orphan_order,
            "unaccepted_order": unaccepted_order,
            "collected_line": collected_line,
        }

    def test_home_counts_use_collection_requests_not_home_orders(self):
        seeded = self._seed()
        overview = self.client.get("/api/superadmin/collections/overview/")
        self.assertEqual(overview.status_code, status.HTTP_200_OK)
        self.assertEqual(
            overview.data["home_collections"],
            LabCollectionRequest.objects.filter(is_deleted=False).count(),
        )
        home_orders = DiagnosticOrder.objects.filter(sample_collection_mode="home").count()
        self.assertNotEqual(overview.data["home_collections"], home_orders)
        listing = self.client.get("/api/superadmin/collections/home/", {"lab": str(self.org.id), "page_size": 50})
        ids = {row["id"] for row in listing.data["results"]}
        self.assertIn(str(seeded["collected"].id), ids)
        self.assertIn(str(seeded["pending"].id), ids)
        self.assertNotIn(str(seeded["unaccepted_order"].id), ids)
        self.assertEqual(overview.data["date_fields"]["home_collections"], "preferred_date")
        self.assertEqual(overview.data["count_sources"]["home_collections"], "LabCollectionRequest")

    def test_visit_counts_use_visit_appointments(self):
        self._seed()
        overview = self.client.get("/api/superadmin/collections/overview/")
        self.assertEqual(
            overview.data["lab_visits"],
            LabVisitAppointment.objects.filter(is_deleted=False).count(),
        )
        listing = self.client.get("/api/superadmin/collections/visits/", {"lab": str(self.org.id), "page_size": 50})
        statuses = {row["status"] for row in listing.data["results"]}
        self.assertIn(AppointmentStatus.CHECKED_IN, statuses)
        self.assertEqual(overview.data["date_fields"]["lab_visits"], "appointment_date")

    def test_status_buckets_use_stored_statuses(self):
        self._seed()
        overview = self.client.get("/api/superadmin/collections/overview/")
        self.assertEqual(
            overview.data["collected"],
            LabCollectionRequest.objects.filter(is_deleted=False, collection_status=CollectionStatus.COLLECTED).count(),
        )
        self.assertEqual(
            overview.data["pending_collections"],
            LabCollectionRequest.objects.filter(is_deleted=False, collection_status=CollectionStatus.PENDING).count(),
        )
        self.assertEqual(
            overview.data["failed_collections"],
            LabCollectionRequest.objects.filter(is_deleted=False, collection_status=CollectionStatus.FAILED).count(),
        )
        self.assertEqual(
            overview.data["checked_in_visits"],
            LabVisitAppointment.objects.filter(is_deleted=False, status=AppointmentStatus.CHECKED_IN).count(),
        )
        self.assertEqual(
            overview.data["no_show_visits"],
            LabVisitAppointment.objects.filter(is_deleted=False, status=AppointmentStatus.NO_SHOW).count(),
        )

    def test_missing_fields_return_not_recorded(self):
        seeded = self._seed()
        detail = self.client.get(f"/api/superadmin/collections/home/{seeded['collected'].id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["phlebotomist"], NOT_RECORDED)
        self.assertEqual(detail.data["confirmed_date"], NOT_RECORDED)
        self.assertEqual(detail.data["confirmed_slot"], NOT_RECORDED)
        self.assertEqual(detail.data["samples"][0]["sample_barcode"], NOT_RECORDED)
        self.assertEqual(detail.data["samples"][0]["received_at_lab"], NOT_RECORDED)
        self.assertEqual(detail.data["samples"][0]["rejected_reason"], NOT_RECORDED)
        self.assertEqual(detail.data["samples"][0]["execution_status"], TestExecutionStatus.PENDING)
        failed = self.client.get(f"/api/superadmin/collections/home/{seeded['failed'].id}/")
        self.assertEqual(failed.data["failure_reason"], "No response")
        visit = self.client.get(f"/api/superadmin/collections/visits/{seeded['visit'].id}/")
        self.assertEqual(visit.data["no_show_reason"], NOT_RECORDED)
        noshow = self.client.get(f"/api/superadmin/collections/visits/{seeded['noshow'].id}/")
        self.assertEqual(noshow.data["no_show_reason"], "Patient unavailable")
        self.assertEqual(detail.data["patient_phone"], "98XXXX0901")

    def test_sample_tracking_does_not_invent_rows(self):
        seeded = self._seed()
        samples = self.client.get("/api/superadmin/collections/samples/", {"page_size": 100})
        self.assertEqual(samples.status_code, status.HTTP_200_OK)
        collected_rows = [row for row in samples.data["results"] if row["order_id"] == str(seeded["collected"].diagnostic_order_id)]
        self.assertTrue(collected_rows)
        self.assertFalse(collected_rows[0]["sample_tracking_recorded"])
        self.assertEqual(collected_rows[0]["sample_barcode"], NOT_RECORDED)
        self.assertEqual(LabSampleTracking.objects.filter(test_line=seeded["collected_line"]).count(), 0)
        LabSampleTracking.objects.create(
            test_line=seeded["collected_line"],
            sample_barcode=f"BC-{uuid.uuid4().hex[:8]}",
            sample_type="BLOOD",
            sample_status=SampleStatus.COLLECTED,
            collected_at=timezone.now(),
        )
        recorded = self.client.get("/api/superadmin/collections/samples/", {"search": seeded["collected"].diagnostic_order.order_number})
        self.assertTrue(recorded.data["results"][0]["sample_tracking_recorded"])
        self.assertNotEqual(recorded.data["results"][0]["sample_barcode"], NOT_RECORDED)
        self.assertEqual(recorded.data["results"][0]["received_at_lab"], NOT_RECORDED)

    def test_delayed_and_missing_update_queues(self):
        seeded = self._seed()
        delayed = self.client.get("/api/superadmin/collections/exceptions/", {"queue": "delayed_collection", "page_size": 50})
        delayed_ids = {row["id"] for row in delayed.data["results"]}
        self.assertIn(str(seeded["pending"].id), delayed_ids)
        delayed_visit = self.client.get("/api/superadmin/collections/exceptions/", {"queue": "delayed_visit", "page_size": 50})
        self.assertIn(str(seeded["delayed_visit"].id), {row["id"] for row in delayed_visit.data["results"]})
        missing = self.client.get("/api/superadmin/collections/exceptions/", {"queue": "missing_updates", "page_size": 50})
        missing_ids = {row.get("id") for row in missing.data["results"]}
        self.assertIn(str(seeded["missing"].id), missing_ids)
        orphan_orders = {row.get("order_id") for row in missing.data["results"]}
        self.assertIn(str(seeded["orphan_order"].id), orphan_orders)
        failed = self.client.get("/api/superadmin/collections/exceptions/", {"queue": "failed_collection", "page_size": 50})
        self.assertIn(str(seeded["failed"].id), {row["id"] for row in failed.data["results"]})

    def test_tenant_wide_totals_equal_sum_of_records(self):
        self._seed()
        overview = self.client.get("/api/superadmin/collections/overview/")
        labs = self.client.get("/api/superadmin/collections/labs/", {"page_size": 100})
        home_sum = sum(row["home_collections"] for row in labs.data["results"])
        visit_sum = sum(row["lab_visits"] for row in labs.data["results"])
        self.assertEqual(overview.data["home_collections"], home_sum)
        self.assertEqual(overview.data["lab_visits"], visit_sum)
        self.assertEqual(home_sum, LabCollectionRequest.objects.filter(is_deleted=False).count())
        self.assertEqual(visit_sum, LabVisitAppointment.objects.filter(is_deleted=False).count())
        city = next(row for row in labs.data["results"] if row["id"] == str(self.org.id))
        west = next(row for row in labs.data["results"] if row["id"] == str(self.other_org.id))
        self.assertGreaterEqual(city["home_collections"], 3)
        self.assertGreaterEqual(west["home_collections"], 1)
        detail = self.client.get(f"/api/superadmin/collections/labs/{self.org.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertTrue(detail.data["home"])

    def test_permissions_clinical_exclusion_and_get_only(self):
        seeded = self._seed()
        overview = self.client.get("/api/superadmin/collections/overview/")
        detail = self.client.get(f"/api/superadmin/collections/home/{seeded['collected'].id}/")
        for payload in (overview.data, detail.data):
            self.assertTrue(CLINICAL_KEYS.isdisjoint(set(_walk_keys(payload))))
        posted = self.client.post("/api/superadmin/collections/overview/", {}, format="json")
        self.assertEqual(posted.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        permission = Permission.objects.get(
            content_type__app_label="labs",
            codename="view_labcollectionrequest",
        )
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)
        denied = self.client.get("/api/superadmin/collections/overview/")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        doctor = User.objects.create_user(username="9000000908", password="testpass123", is_active=True, is_staff=True)
        group, _ = Group.objects.get_or_create(name="doctor")
        doctor.groups.add(group)
        self._auth(doctor)
        forbidden = self.client.get("/api/superadmin/collections/overview/")
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        admin, _ = ensure_super_admin(phone="9000000901", first_name="Super", last_name="Admin")
        self._auth(admin)
        implemented = self.client.get("/api/superadmin/modules/collections/")
        self.assertEqual(implemented.status_code, status.HTTP_200_OK)
        self.assertEqual(implemented.data["status"], "implemented")
        dashboard = self.client.get("/api/superadmin/overview/")
        queues = {item["key"]: item for item in dashboard.data["queues"]}
        self.assertEqual(queues["collections"]["status"], "connected")
        self.assertIsInstance(queues["collections"]["value"], int)
