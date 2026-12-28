"""ALL-items home collection rule: mixed home+visit orders are Visit."""

from __future__ import annotations

import uuid
from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from clinic.models import Clinic, ClinicAddress
from consultations_core.models.investigation import (
    ConsultationInvestigations,
    InvestigationItem,
    InvestigationSource,
    InvestigationStatus,
    InvestigationUrgency,
)
from diagnostics_engine.domain.investigation_resolution import (
    derive_sample_collection_mode,
    load_convertible_investigation_items,
    recompute_order_collection_eligibility,
)
from diagnostics_engine.domain.order_creation import DiagnosticOrderCreationService
from diagnostics_engine.domain.recommendation import LabRecommendationService
from diagnostics_engine.models import (
    DiagnosticCategory,
    DiagnosticOrderItem,
    DiagnosticPackage,
    DiagnosticPackageItem,
    DiagnosticServiceMaster,
)
from diagnostics_engine.models.choices import OrderLineType
from diagnostics_engine.tests.test_order_creation_service import (
    _consultation_with_investigations,
    _doctor_user_and_profile,
    _lab_org_and_branch,
)
from diagnostics_engine.tests.test_routing_service import _branch_with_area_and_org
from doctor.models import doctor as DoctorProfile
from labs.choices.auth import LabUserRole
from labs.choices.workflow import LabAssignmentStatus
from labs.models import (
    BranchPackagePricing,
    BranchServicePricing,
    LabCollectionRequest,
    LabOrderAssignment,
    LabUser,
    LabVisitAppointment,
)
from labs.services.workflow_transitions import accept_assignment
from patient_account.models import PatientAddress

User = get_user_model()


def _enable_branch_home(branch):
    org = branch.organization
    org.home_collection_available = True
    org.save(update_fields=["home_collection_available"])
    branch.home_collection_available = True
    branch.walk_in_collection_available = True
    branch.save(update_fields=["home_collection_available", "walk_in_collection_available"])


def _price_service(branch, svc, *, home: bool):
    past = timezone.now().date() - timedelta(days=7)
    BranchServicePricing.objects.update_or_create(
        branch=branch,
        service=svc,
        defaults={
            "selling_price": Decimal("50.00"),
            "platform_margin_type": "flat",
            "platform_margin_value": Decimal("5"),
            "doctor_commission_type": "flat",
            "doctor_commission_value": Decimal("2"),
            "valid_from": past,
            "home_collection_supported": home,
            "is_active": True,
            "is_available": True,
        },
    )


def _price_package(branch, pkg, *, home: bool):
    past = timezone.now().date() - timedelta(days=7)
    BranchPackagePricing.objects.update_or_create(
        branch=branch,
        package=pkg,
        defaults={
            "mrp": 150,
            "selling_price": Decimal("120.00"),
            "platform_margin_type": "flat",
            "platform_margin_value": Decimal("10"),
            "doctor_commission_type": "flat",
            "doctor_commission_value": Decimal("3"),
            "valid_from": past,
            "home_collection_supported": home,
            "is_active": True,
            "is_available": True,
        },
    )


def _add_catalog_item(consultation, svc, *, position: int):
    ci = ConsultationInvestigations.objects.get(consultation=consultation)
    return InvestigationItem.objects.create(
        investigations=ci,
        source=InvestigationSource.CATALOG,
        catalog_item=svc,
        name=svc.name,
        investigation_type="lab",
        urgency=InvestigationUrgency.ROUTINE,
        status=InvestigationStatus.SUGGESTED,
        position=position,
    )


def _add_package_item(consultation, pkg, *, position: int):
    ci = ConsultationInvestigations.objects.get(consultation=consultation)
    return InvestigationItem.objects.create(
        investigations=ci,
        source=InvestigationSource.PACKAGE,
        diagnostic_package=pkg,
        name=pkg.name,
        investigation_type="package",
        urgency=InvestigationUrgency.ROUTINE,
        status=InvestigationStatus.SUGGESTED,
        position=position,
    )


class MixedCollectionTypeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = DiagnosticCategory.objects.create(
            name="Cat Mix",
            code=f"CAT-MIX-{uuid.uuid4().hex[:6]}",
        )
        cls.home_svc = DiagnosticServiceMaster.objects.create(
            code=f"home_{uuid.uuid4().hex[:6]}",
            name="ANA Profile",
            category=cls.cat,
            home_collection_possible=True,
        )
        cls.home_svc_2 = DiagnosticServiceMaster.objects.create(
            code=f"home2_{uuid.uuid4().hex[:6]}",
            name="CBC Home",
            category=cls.cat,
            home_collection_possible=True,
        )
        cls.visit_svc = DiagnosticServiceMaster.objects.create(
            code=f"visit_{uuid.uuid4().hex[:6]}",
            name="24 Hour Ambulatory Blood Pressure Monitoring",
            category=cls.cat,
            home_collection_possible=False,
        )
        cls.home_pkg = DiagnosticPackage.objects.create(
            lineage_code=f"ln_home_{uuid.uuid4().hex[:6]}",
            version=1,
            is_latest=True,
            name="Home Package",
            category=cls.cat,
        )
        DiagnosticPackageItem.objects.create(
            package=cls.home_pkg,
            service=cls.home_svc,
            quantity=1,
            is_mandatory=True,
            display_order=1,
        )
        cls.visit_pkg = DiagnosticPackage.objects.create(
            lineage_code=f"ln_visit_{uuid.uuid4().hex[:6]}",
            version=1,
            is_latest=True,
            name="Visit Package",
            category=cls.cat,
        )
        DiagnosticPackageItem.objects.create(
            package=cls.visit_pkg,
            service=cls.visit_svc,
            quantity=1,
            is_mandatory=True,
            display_order=1,
        )
        _, cls.branch = _lab_org_and_branch()
        _enable_branch_home(cls.branch)
        _price_service(cls.branch, cls.home_svc, home=True)
        _price_service(cls.branch, cls.home_svc_2, home=True)
        _price_service(cls.branch, cls.visit_svc, home=False)
        _price_package(cls.branch, cls.home_pkg, home=True)
        _price_package(cls.branch, cls.visit_pkg, home=False)

    def setUp(self):
        clinic = Clinic.objects.create(name=f"C-{uuid.uuid4().hex[:4]}")
        self.user, self.doc_profile = _doctor_user_and_profile(clinic)

    def _consult(self, svc):
        consultation, *_ = _consultation_with_investigations(
            self.user,
            self.doc_profile,
            with_catalog=True,
            svc=svc,
        )
        return consultation

    def _create(self, consultation, *, branch=True):
        return DiagnosticOrderCreationService.create_order_from_consultation(
            consultation=consultation,
            branch=self.branch if branch else None,
            created_by=self.user,
        ).order

    def test_all_home_tests_are_home(self):
        consultation = self._consult(self.home_svc)
        _add_catalog_item(consultation, self.home_svc_2, position=2)
        order = self._create(consultation)
        self.assertEqual(order.sample_collection_mode, "home")
        self.assertTrue(all(item.is_home_collection_eligible for item in order.items.all()))

    def test_all_visit_tests_are_lab(self):
        consultation = self._consult(self.visit_svc)
        order = self._create(consultation)
        self.assertEqual(order.sample_collection_mode, "lab")

    def test_mixed_test_and_test_are_lab(self):
        consultation = self._consult(self.home_svc)
        _add_catalog_item(consultation, self.visit_svc, position=2)
        order = self._create(consultation)
        self.assertEqual(order.sample_collection_mode, "lab")
        flags = {
            item.service_id: item.is_home_collection_eligible
            for item in order.items.filter(line_type=OrderLineType.TEST)
        }
        self.assertTrue(flags[self.home_svc.id])
        self.assertFalse(flags[self.visit_svc.id])

    def test_mixed_test_and_package_are_lab(self):
        consultation = self._consult(self.home_svc)
        _add_package_item(consultation, self.visit_pkg, position=2)
        order = self._create(consultation)
        self.assertEqual(order.sample_collection_mode, "lab")

    def test_mixed_package_and_package_are_lab(self):
        consultation, *_ = _consultation_with_investigations(
            self.user,
            self.doc_profile,
            with_catalog=False,
            with_package=True,
            pkg=self.home_pkg,
        )
        _add_package_item(consultation, self.visit_pkg, position=2)
        order = self._create(consultation)
        self.assertEqual(order.sample_collection_mode, "lab")

    def test_recommendation_matches_order_creation_for_mixed(self):
        consultation = self._consult(self.home_svc)
        _add_catalog_item(consultation, self.visit_svc, position=2)
        inv_items = load_convertible_investigation_items(consultation)
        derived = derive_sample_collection_mode(inv_items, branch=self.branch)
        rec = LabRecommendationService.recommend(consultation=consultation, branch=self.branch)
        order = self._create(consultation)
        self.assertEqual(derived, "lab")
        self.assertEqual(rec.collection_mode, "lab")
        self.assertEqual(order.sample_collection_mode, rec.collection_mode)

    def test_recompute_after_branch_assignment_uses_branch_sku(self):
        consultation = self._consult(self.home_svc)
        order = self._create(consultation, branch=False)
        self.assertEqual(order.sample_collection_mode, "home")
        _price_service(self.branch, self.home_svc, home=False)
        try:
            order.branch = self.branch
            order.save(update_fields=["branch", "updated_at"])
            mode = recompute_order_collection_eligibility(order, self.branch)
            order.refresh_from_db()
            item = order.items.get()
            self.assertEqual(mode, "lab")
            self.assertEqual(order.sample_collection_mode, "lab")
            self.assertFalse(item.is_home_collection_eligible)
        finally:
            _price_service(self.branch, self.home_svc, home=True)

    def test_accept_mixed_order_creates_visit_appointment(self):
        consultation = self._consult(self.home_svc)
        _add_catalog_item(consultation, self.visit_svc, position=2)
        order = self._create(consultation)
        assignment = LabOrderAssignment.objects.create(
            diagnostic_order=order,
            lab_branch=self.branch,
            status=LabAssignmentStatus.PENDING,
        )
        labadmin_group, _ = Group.objects.get_or_create(name="labadmin")
        lab_user_account = User.objects.create_user(
            username=f"labmix_{uuid.uuid4().hex[:8]}",
            password="testpass123",
        )
        lab_user_account.groups.add(labadmin_group)
        lab_user = LabUser.objects.create(
            user=lab_user_account,
            organization=self.branch.organization,
            branch=self.branch,
            role=LabUserRole.ADMIN,
            employee_code=f"EMP-{uuid.uuid4().hex[:6]}",
            is_primary_admin=True,
        )
        from labs.tests.support.workflow_factories import confirm_patient_payment

        confirm_patient_payment(assignment)
        accept_assignment(assignment.id, lab_user)
        self.assertTrue(LabVisitAppointment.objects.filter(diagnostic_order=order).exists())
        self.assertFalse(LabCollectionRequest.objects.filter(diagnostic_order=order).exists())

    def test_backfill_rewrites_pending_mixed_home_and_skips_accepted(self):
        consultation = self._consult(self.home_svc)
        _add_catalog_item(consultation, self.visit_svc, position=2)
        pending_order = self._create(consultation)
        pending_order.sample_collection_mode = "home"
        pending_order.save(update_fields=["sample_collection_mode"])
        LabOrderAssignment.objects.create(
            diagnostic_order=pending_order,
            lab_branch=self.branch,
            status=LabAssignmentStatus.PENDING,
        )

        accepted_consultation = self._consult(self.home_svc)
        _add_catalog_item(accepted_consultation, self.visit_svc, position=2)
        accepted_order = self._create(accepted_consultation)
        accepted_order.sample_collection_mode = "home"
        accepted_order.save(update_fields=["sample_collection_mode"])
        LabOrderAssignment.objects.create(
            diagnostic_order=accepted_order,
            lab_branch=self.branch,
            status=LabAssignmentStatus.ACCEPTED,
        )

        out = StringIO()
        call_command("backfill_mixed_collection_mode", stdout=out)
        pending_order.refresh_from_db()
        accepted_order.refresh_from_db()
        self.assertEqual(pending_order.sample_collection_mode, "lab")
        self.assertEqual(accepted_order.sample_collection_mode, "home")
        self.assertIn(accepted_order.order_number, out.getvalue())


class MixedCollectionRoutingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = DiagnosticCategory.objects.create(
            name="Cat Mix RT",
            code=f"CAT-MIXRT-{uuid.uuid4().hex[:6]}",
        )
        cls.home_svc = DiagnosticServiceMaster.objects.create(
            code=f"home_rt_{uuid.uuid4().hex[:6]}",
            name="Home Routing Test",
            category=cls.cat,
            home_collection_possible=True,
        )
        cls.visit_svc = DiagnosticServiceMaster.objects.create(
            code=f"visit_rt_{uuid.uuid4().hex[:6]}",
            name="Visit Routing Test",
            category=cls.cat,
            home_collection_possible=False,
        )
        _, cls.branch = _branch_with_area_and_org()
        _enable_branch_home(cls.branch)
        _price_service(cls.branch, cls.home_svc, home=True)
        _price_service(cls.branch, cls.visit_svc, home=False)

    def setUp(self):
        self.clinic = Clinic.objects.create(name=f"RT-Clinic-{uuid.uuid4().hex[:6]}")
        ClinicAddress.objects.create(
            clinic=self.clinic,
            address="Clinic Rd",
            address2="",
            city="City",
            state="State",
            pincode="400001",
            latitude=Decimal("19.0760"),
            longitude=Decimal("72.8777"),
        )
        self.user = User.objects.create_user(
            username=f"doc_mixrt_{uuid.uuid4().hex[:10]}",
            password="testpass123",
            first_name="Doc",
            last_name="RT",
        )
        self.doc_profile = DoctorProfile.objects.create(
            user=self.user,
            primary_specialization="General",
        )
        self.doc_profile.clinics.add(self.clinic)

    def test_routing_uses_visit_eligibility_for_mixed_orders(self):
        consultation, encounter, profile, _, _, _ = _consultation_with_investigations(
            self.user,
            self.doc_profile,
            with_catalog=True,
            svc=self.home_svc,
        )
        _add_catalog_item(consultation, self.visit_svc, position=2)
        from consultations_core.models.encounter import ClinicalEncounter

        ClinicalEncounter.objects.filter(pk=encounter.pk).update(clinic=self.clinic)
        encounter.refresh_from_db()
        consultation.refresh_from_db()
        PatientAddress.objects.create(
            account=profile.account,
            address_type=PatientAddress.HOME,
            street="Home",
            city="Mumbai",
            state="MH",
            pincode="400001",
            country="India",
        )

        with self.captureOnCommitCallbacks(execute=True):
            order = DiagnosticOrderCreationService.create_order_from_consultation(
                consultation=consultation,
                branch=None,
                created_by=self.user,
            ).order
        order.refresh_from_db()
        self.assertEqual(order.sample_collection_mode, "lab")
        self.assertEqual(order.branch_id, self.branch.id)
        home_item = DiagnosticOrderItem.objects.get(order=order, service=self.home_svc)
        visit_item = DiagnosticOrderItem.objects.get(order=order, service=self.visit_svc)
        self.assertTrue(home_item.is_home_collection_eligible)
        self.assertFalse(visit_item.is_home_collection_eligible)
