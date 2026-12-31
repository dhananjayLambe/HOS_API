"""Super Admin routing control room APIs."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from clinic.models import Clinic
from consultations_core.models.consultation import Consultation
from consultations_core.services.encounter_service import EncounterService
from diagnostics_engine.choices.routing import (
    AssignmentStatus,
    RecommendationConfidence,
    RecommendationLabel,
    RoutingEventType,
    RoutingLocationSource,
    RoutingStatus,
)
from diagnostics_engine.models import DiagnosticCategory, DiagnosticOrder, DiagnosticServiceMaster
from diagnostics_engine.models.choices import OrderStatus
from diagnostics_engine.models.routing import (
    EligibleLabSnapshot,
    RoutingDecisionSnapshot,
    RoutingEvent,
    RoutingLabOrderAssignment,
    RoutingRun,
)
from doctor.models import doctor as Doctor
from labs.choices.auth import LabType, RegistrationStatus
from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabAddress, LabBranch, LabOrganization
from labs.models.branch_pricing import BranchServiceArea
from labs.models.lab_workflow import LabOrderAssignment
from patient_account.models import PatientAccount, PatientProfile


CLINICAL_KEYS = {
    "structured_result",
    "report_file",
    "file_url",
    "diagnosis",
    "ai_payload",
    "clinical_notes",
}


def _walk_keys(payload):
    if isinstance(payload, dict):
        for key, value in payload.items():
            yield key
            yield from _walk_keys(value)
    elif isinstance(payload, list):
        for item in payload:
            yield from _walk_keys(item)


class SuperAdminRoutingManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000801", first_name="Super", last_name="Admin")
        self._auth(self.super_admin)
        self.clinic = Clinic.objects.create(
            name="Routing Clinic",
            contact_number_primary="9876543210",
            email_address="routingclinic@example.com",
            registration_number="REG-ROUTE-1",
        )
        self.doctor_user = User.objects.create_user(
            username="9000000802",
            password="testpass123",
            first_name="Asha",
            last_name="Rao",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        self.doctor_user.groups.add(group)
        self.doctor = Doctor.objects.create(user=self.doctor_user, primary_specialization="General")
        self.doctor.clinics.add(self.clinic)
        self.org, self.branch = self._lab("City Lab", "Andheri", "400001")
        self.other_org, self.other_branch = self._lab("West Lab", "Bandra", "400050")
        self.default_org, self.default_branch = self._lab("Open Lab", "Dadar", "400014")
        self.category = DiagnosticCategory.objects.create(name="Haematology", code=f"C-{uuid.uuid4().hex[:6]}")
        self.cbc = DiagnosticServiceMaster.objects.create(
            code=f"cbc_{uuid.uuid4().hex[:6]}",
            name="CBC",
            category=self.category,
            tat_hours_default=24,
        )
        BranchServiceArea.objects.create(branch=self.branch, pincode="416002", city="Kolhapur", state="Maharashtra")
        BranchServiceArea.objects.create(branch=self.other_branch, pincode="400050", city="Mumbai", state="Maharashtra")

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

    def _order(self, profile, *, routing="awaiting_assignment", mode="home"):
        encounter = EncounterService.create_encounter(
            clinic=self.clinic,
            patient_account=profile.account,
            patient_profile=profile,
            doctor=self.doctor,
            created_by=self.doctor_user,
        )
        consultation = Consultation.objects.create(encounter=encounter)
        return DiagnosticOrder.objects.create(
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            encounter=encounter,
            consultation=consultation,
            patient_profile=profile,
            doctor=self.doctor,
            branch=self.branch,
            sample_collection_mode=mode,
            status=OrderStatus.CREATED,
            routing_status=routing,
            total_amount_snapshot=Decimal("150.00"),
            final_amount=Decimal("150.00"),
            source="emr",
        )

    def _run(self, order, *, status=RoutingStatus.COMPLETED, pincode="416002", source=RoutingLocationSource.CLINIC_PINCODE, metadata=None, error=None):
        run = RoutingRun.objects.create(
            diagnostic_order=order,
            encounter=order.encounter,
            consultation=order.consultation,
            patient_profile=order.patient_profile,
            clinic=self.clinic,
            doctor=self.doctor_user,
            patient_name_snapshot=order.patient_profile.get_full_name(),
            patient_phone_snapshot=order.patient_profile.account.user.username,
            clinic_name_snapshot=self.clinic.name,
            doctor_name_snapshot="Asha Rao",
            routing_status=status,
            resolved_pincode=pincode,
            resolved_location_source=source,
            requested_collection_mode=order.sample_collection_mode,
            metadata=metadata or {},
            error_message=error,
        )
        if status == RoutingStatus.FAILED:
            run.failed_at = timezone.now()
            run.save(update_fields=["failed_at"])
        elif status in {RoutingStatus.COMPLETED, RoutingStatus.NO_MATCH_FOUND}:
            run.completed_at = timezone.now()
            run.save(update_fields=["completed_at"])
        RoutingEvent.objects.create(
            routing_run=run,
            diagnostic_order=order,
            event_type=RoutingEventType.ROUTING_STARTED,
            source="routing_service",
        )
        if status in {RoutingStatus.COMPLETED, RoutingStatus.NO_MATCH_FOUND}:
            RoutingEvent.objects.create(
                routing_run=run,
                diagnostic_order=order,
                event_type=RoutingEventType.ROUTING_COMPLETED,
                source="routing_service",
                metadata={"outcome": "assigned" if status == RoutingStatus.COMPLETED else "no_match"},
            )
        if status == RoutingStatus.NO_MATCH_FOUND:
            RoutingEvent.objects.create(
                routing_run=run,
                diagnostic_order=order,
                event_type=RoutingEventType.NO_ELIGIBLE_LABS,
                source="routing_service",
                metadata={"reason": "no_eligible_branches", **(metadata or {}).get("no_match_summary", {})},
            )
        if status == RoutingStatus.FAILED:
            RoutingEvent.objects.create(
                routing_run=run,
                diagnostic_order=order,
                event_type=RoutingEventType.ROUTING_FAILED,
                source="routing_service",
            )
        return run

    def _eligible(self, run, lab, branch, *, rank=1, price="150.00"):
        snapshot = EligibleLabSnapshot.objects.create(
            routing_run=run,
            diagnostic_order=run.diagnostic_order,
            lab=lab,
            branch=branch,
            is_eligible=True,
            ranking_position=rank,
            estimated_price=Decimal(price),
            estimated_tat_hours=24,
            distance_km=Decimal("3.50"),
            supports_home_collection=True,
            supports_all_tests=True,
        )
        decision = RoutingDecisionSnapshot.objects.create(
            routing_run=run,
            eligible_lab_snapshot=snapshot,
            recommendation_label=RecommendationLabel.RECOMMENDED,
            recommendation_labels=["recommended"],
            recommendation_confidence=RecommendationConfidence.HIGH,
            distance_score=Decimal("0.8000"),
            price_score=Decimal("0.7000"),
            tat_score=Decimal("0.6000"),
            quality_score=Decimal("0.5000"),
            partner_score=Decimal("0.4000"),
            final_score=Decimal("0.7500"),
            decision_reason="hybrid_scoring_v1",
        )
        return snapshot, decision

    def _reject(self, run, lab, branch, reasons, missing=None):
        return EligibleLabSnapshot.objects.create(
            routing_run=run,
            diagnostic_order=run.diagnostic_order,
            lab=lab,
            branch=branch,
            is_eligible=False,
            ranking_position=None,
            supports_all_tests=False,
            missing_tests_snapshot=missing or [{"service_id": str(self.cbc.id), "code": "missing_test_pricing"}],
            metadata={"ineligibility_reasons": reasons, "reject_sample": True},
        )

    def _winner(self, run, snapshot, decision, lab, branch):
        return RoutingLabOrderAssignment.objects.create(
            diagnostic_order=run.diagnostic_order,
            routing_run=run,
            selected_snapshot=snapshot,
            selected_decision=decision,
            lab=lab,
            branch=branch,
            assignment_status=AssignmentStatus.ASSIGNED,
            patient_name_snapshot=run.patient_name_snapshot,
            patient_phone_snapshot=run.patient_phone_snapshot,
        )

    def _lab_assignment(self, order, branch, *, status=LabAssignmentStatus.PENDING, reason=None):
        assignment = LabOrderAssignment.objects.create(
            diagnostic_order=order,
            lab_branch=branch,
            status=status,
            rejection_reason=reason,
        )
        return assignment

    def _seed_control_room(self):
        _, unstarted_profile = self._patient("9811100801")
        unstarted = self._order(unstarted_profile, routing="awaiting_assignment")

        _, accepted_profile = self._patient("9811100802")
        accepted_order = self._order(accepted_profile, routing="assigned")
        accepted_run = self._run(accepted_order, status=RoutingStatus.COMPLETED)
        snapshot, decision = self._eligible(accepted_run, self.org, self.branch)
        self._winner(accepted_run, snapshot, decision, self.org, self.branch)
        self._lab_assignment(accepted_order, self.branch, status=LabAssignmentStatus.ACCEPTED)

        _, rejected_profile = self._patient("9811100803")
        rejected_order = self._order(rejected_profile, routing="assigned")
        rejected_run = self._run(rejected_order, status=RoutingStatus.COMPLETED)
        snapshot, decision = self._eligible(rejected_run, self.org, self.branch)
        winner = self._winner(rejected_run, snapshot, decision, self.org, self.branch)
        self._lab_assignment(rejected_order, self.branch, status=LabAssignmentStatus.REJECTED, reason="Capacity full")

        _, nomatch_profile = self._patient("9811100804")
        nomatch_order = self._order(nomatch_profile, routing="no_match_found")
        summary = {
            "evaluated_branch_count": 3,
            "rejected_branch_count": 3,
            "reject_snapshots_persisted": 2,
            "ineligibility_reason_histogram": {
                "missing_test_pricing": 3,
                "outside_service_area": 1,
            },
        }
        nomatch_run = self._run(
            nomatch_order,
            status=RoutingStatus.NO_MATCH_FOUND,
            metadata={"no_match_summary": summary},
        )
        self._reject(nomatch_run, self.org, self.branch, ["missing_test_pricing"])
        self._reject(nomatch_run, self.other_org, self.other_branch, ["missing_test_pricing", "outside_service_area"])

        _, failed_profile = self._patient("9811100805")
        failed_order = self._order(failed_profile, routing="routing_failed")
        failed_run = self._run(failed_order, status=RoutingStatus.FAILED, error="routing_failed", pincode=None)

        return {
            "unstarted": unstarted,
            "accepted_run": accepted_run,
            "rejected_run": rejected_run,
            "rejected_winner": winner,
            "nomatch_run": nomatch_run,
            "failed_run": failed_run,
        }

    def test_overview_counts_follow_routing_records(self):
        seeded = self._seed_control_room()
        response = self.client.get("/api/superadmin/assignments/overview/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data
        self.assertEqual(data["routing_requests"], RoutingRun.objects.count())
        self.assertNotEqual(data["routing_requests"], DiagnosticOrder.objects.count())
        self.assertEqual(data["assigned"], RoutingLabOrderAssignment.objects.count())
        self.assertEqual(data["completed_runs"], 2)
        self.assertEqual(data["no_match_found"], 1)
        self.assertEqual(data["failed"], 1)
        self.assertEqual(data["routing_completed"], 3)
        self.assertEqual(data["lab_accepted"], 1)
        self.assertEqual(data["lab_rejected"], 1)
        self.assertEqual(data["routing_not_started"], 1)
        self.assertEqual(seeded["rejected_winner"].assignment_status, AssignmentStatus.ASSIGNED)
        self.assertNotEqual(data["lab_accepted"], data["routing_completed"])
        histogram = {row["code"]: row["count"] for row in data["no_match_reason_histogram"]}
        self.assertEqual(histogram["missing_test_pricing"], 3)
        self.assertEqual(histogram["outside_service_area"], 1)
        self.assertEqual(data["count_sources"]["routing_requests"], "RoutingRun")
        self.assertEqual(data["count_sources"]["lab_accepted"], "LabOrderAssignment")

    def test_history_uses_historical_pincode_and_masked_phone(self):
        seeded = self._seed_control_room()
        response = self.client.get("/api/superadmin/assignments/runs/", {"search": seeded["accepted_run"].diagnostic_order.order_number})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        row = response.data["results"][0]
        self.assertEqual(row["resolved_pincode"], "416002")
        self.assertEqual(row["resolved_location_source"], RoutingLocationSource.CLINIC_PINCODE)
        self.assertEqual(row["patient_phone"], "98XXXX0802")
        self.assertEqual(row["lab_assignment_status"], LabAssignmentStatus.ACCEPTED)
        self.assertEqual(row["routing_assignment_status"], AssignmentStatus.ASSIGNED)
        self.assertNotEqual(row["patient_phone"], "9811100802")

    def test_run_detail_ranking_rejects_and_separate_acceptance(self):
        seeded = self._seed_control_room()
        accepted = self.client.get(f"/api/superadmin/assignments/runs/{seeded['accepted_run'].id}/")
        self.assertEqual(accepted.status_code, status.HTTP_200_OK)
        self.assertEqual(accepted.data["eligible_labs"][0]["ranking_position"], 1)
        self.assertEqual(accepted.data["eligible_labs"][0]["decision"]["decision_reason"], "hybrid_scoring_v1")
        self.assertEqual(accepted.data["winner"]["assignment_status"], AssignmentStatus.ASSIGNED)
        self.assertEqual(accepted.data["lab_assignment"]["status"], LabAssignmentStatus.ACCEPTED)
        self.assertEqual(accepted.data["rejected_labs"], [])
        self.assertFalse(accepted.data["successful_run_rejects_recorded"])

        nomatch = self.client.get(f"/api/superadmin/assignments/runs/{seeded['nomatch_run'].id}/")
        self.assertEqual(nomatch.status_code, status.HTTP_200_OK)
        self.assertTrue(nomatch.data["reject_samples_capped"])
        self.assertEqual(nomatch.data["rejected_branch_count"], 3)
        self.assertEqual(len(nomatch.data["rejected_labs"]), 2)
        reasons = {item["code"] for item in nomatch.data["rejected_labs"][0]["ineligibility_reasons"]}
        self.assertTrue(reasons)
        self.assertEqual(nomatch.data["rejected_labs"][0]["missing_tests"][0]["name"], "CBC")
        self.assertEqual(nomatch.data["primary_no_match_reason"]["code"], "missing_test_pricing")

        failed = self.client.get(f"/api/superadmin/assignments/runs/{seeded['failed_run'].id}/")
        self.assertEqual(failed.data["error_message"], "routing_failed")

        rejected = self.client.get(f"/api/superadmin/assignments/runs/{seeded['rejected_run'].id}/")
        self.assertEqual(rejected.data["lab_assignment"]["status"], LabAssignmentStatus.REJECTED)
        self.assertFalse(rejected.data["automatic_reroute"])

    def test_pincode_coverage_keeps_default_allow_separate(self):
        self._seed_control_room()
        listing = self.client.get("/api/superadmin/assignments/pincodes/")
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        codes = {row["pincode"] for row in listing.data["results"]}
        self.assertIn("416002", codes)
        self.assertIn("unknown", codes)
        detail = self.client.get("/api/superadmin/assignments/pincodes/416002/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        explicit_ids = {row["branch_id"] for row in detail.data["explicit_coverage"]}
        default_ids = {row["branch_id"] for row in detail.data["default_allow_branches"]}
        self.assertIn(str(self.branch.id), explicit_ids)
        self.assertIn(str(self.default_branch.id), default_ids)
        self.assertNotIn(str(self.default_branch.id), explicit_ids)
        self.assertEqual(detail.data["place_source"], "branch_service_area")
        self.assertEqual(detail.data["city"], "Kolhapur")

    def test_lab_stats_use_operational_acceptance(self):
        self._seed_control_room()
        response = self.client.get("/api/superadmin/assignments/labs/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        city = next(row for row in response.data["results"] if row["id"] == str(self.org.id))
        self.assertEqual(city["selected"], 2)
        self.assertEqual(city["lab_accepted"], 1)
        self.assertEqual(city["lab_rejected"], 1)
        detail = self.client.get(f"/api/superadmin/assignments/labs/{self.org.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(len(detail.data["runs"]), 2)

    def test_exceptions_include_no_match_reasons_and_unstarted_orders(self):
        seeded = self._seed_control_room()
        response = self.client.get("/api/superadmin/assignments/exceptions/", {"queue": "no_match_found"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["primary_no_match_reason"]["code"], "missing_test_pricing")
        failed = self.client.get("/api/superadmin/assignments/exceptions/", {"queue": "routing_failed"})
        self.assertEqual(failed.data["results"][0]["error_message"], "routing_failed")
        rejected = self.client.get("/api/superadmin/assignments/exceptions/", {"queue": "lab_rejected"})
        self.assertFalse(rejected.data["results"][0]["automatic_reroute"])
        unstarted = self.client.get("/api/superadmin/assignments/exceptions/", {"queue": "routing_not_started"})
        self.assertEqual(unstarted.data["results"][0]["order_number"], seeded["unstarted"].order_number)
        self.assertEqual(unstarted.data["results"][0]["patient_phone"], "98XXXX0801")

    def test_missing_no_match_summary_does_not_invent_reasons(self):
        _, profile = self._patient("9811100806")
        order = self._order(profile, routing="no_match_found")
        run = self._run(order, status=RoutingStatus.NO_MATCH_FOUND, metadata={})
        detail = self.client.get(f"/api/superadmin/assignments/runs/{run.id}/")
        self.assertEqual(detail.data["reason_status"], "reason not recorded")
        self.assertEqual(detail.data["rejected_labs"], [])

    def test_period_filter_uses_django_timezone(self):
        _, profile = self._patient("9811100807")
        order = self._order(profile, routing="assigned")
        run = self._run(order, status=RoutingStatus.COMPLETED)
        RoutingRun.objects.filter(pk=run.pk).update(started_at=datetime(2026, 12, 30, 20, 0, tzinfo=dt_timezone.utc))
        with override_settings(TIME_ZONE="Asia/Kolkata", USE_TZ=True):
            today = self.client.get(
                "/api/superadmin/assignments/runs/",
                {"period": "custom", "date_from": "2026-12-31", "date_to": "2026-12-31"},
            )
            yesterday = self.client.get(
                "/api/superadmin/assignments/runs/",
                {"period": "custom", "date_from": "2026-12-30", "date_to": "2026-12-30"},
            )
        self.assertEqual(today.data["count"], 1)
        self.assertEqual(yesterday.data["count"], 0)

    def test_permissions_and_clinical_exclusion(self):
        seeded = self._seed_control_room()
        overview = self.client.get("/api/superadmin/assignments/overview/")
        detail = self.client.get(f"/api/superadmin/assignments/runs/{seeded['nomatch_run'].id}/")
        for payload in (overview.data, detail.data):
            self.assertTrue(CLINICAL_KEYS.isdisjoint(set(_walk_keys(payload))))

        permission = Permission.objects.get(
            content_type__app_label="diagnostics_engine",
            codename="view_routinglaborderassignment",
        )
        self.super_admin.user_permissions.remove(permission)
        self.super_admin = User.objects.get(pk=self.super_admin.pk)
        self._auth(self.super_admin)
        denied = self.client.get("/api/superadmin/assignments/overview/")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

        doctor = User.objects.create_user(username="9000000808", password="testpass123", is_active=True, is_staff=True)
        group, _ = Group.objects.get_or_create(name="doctor")
        doctor.groups.add(group)
        self._auth(doctor)
        forbidden = self.client.get("/api/superadmin/assignments/overview/")
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        module = self.client.get("/api/superadmin/modules/assignments/")
        self.assertEqual(module.status_code, status.HTTP_403_FORBIDDEN)

        self._auth(self.super_admin)
        # Restore permission by reloading original super admin fixture user from ensure path.
        admin, _ = ensure_super_admin(phone="9000000801", first_name="Super", last_name="Admin")
        self._auth(admin)
        implemented = self.client.get("/api/superadmin/modules/assignments/")
        self.assertEqual(implemented.status_code, status.HTTP_200_OK)
        self.assertEqual(implemented.data["status"], "implemented")
