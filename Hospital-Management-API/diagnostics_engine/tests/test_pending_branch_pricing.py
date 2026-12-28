"""Snapshot assigned-branch prices onto items created without a branch."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from clinic.models import Clinic
from diagnostics_engine.domain.order_creation import DiagnosticOrderCreationService
from diagnostics_engine.domain.pending_branch_pricing import apply_pending_branch_pricing
from diagnostics_engine.tests.test_order_creation_service import (
    _consultation_with_investigations,
    _doctor_user_and_profile,
    _lab_org_and_branch,
    _pricing,
)
from labs.api.services.lab_order_booking import payment_for_order

User = get_user_model()


class PendingBranchPricingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from diagnostics_engine.models import DiagnosticCategory, DiagnosticPackage, DiagnosticServiceMaster

        cls.cat = DiagnosticCategory.objects.create(name="Cat PBP", code=f"CAT-PBP-{uuid.uuid4().hex[:6]}")
        cls.svc = DiagnosticServiceMaster.objects.create(
            code=f"svc_pbp_{uuid.uuid4().hex[:6]}",
            name="Pending Price Svc",
            category=cls.cat,
        )
        cls.pkg = DiagnosticPackage.objects.create(
            lineage_code=f"ln_pbp_{uuid.uuid4().hex[:6]}",
            version=1,
            is_latest=True,
            name="Pending Price Pkg",
            category=cls.cat,
        )
        _, cls.branch = _lab_org_and_branch()
        _pricing(cls.branch, cls.svc, cls.pkg, svc_price=Decimal("800.00"), pkg_price=Decimal("120.00"))

    def setUp(self):
        self.user, self.doc_profile = _doctor_user_and_profile(Clinic.objects.create(name=f"C-{uuid.uuid4().hex[:4]}"))

    def test_assignment_snapshots_pending_branch_price(self):
        consultation, _, _, _, _, _ = _consultation_with_investigations(
            self.user, self.doc_profile, with_catalog=True, svc=self.svc
        )
        result = DiagnosticOrderCreationService.create_order_from_consultation(
            consultation=consultation,
            branch=None,
            created_by=self.user,
        )
        order = result.order
        item = order.items.get()
        self.assertEqual(item.price_snapshot, Decimal("0.00"))
        self.assertTrue(item.metadata_snapshot.get("pricing_pending_branch"))

        order.branch = self.branch
        order.save(update_fields=["branch", "updated_at"])
        updated = apply_pending_branch_pricing(order, self.branch)

        item.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(updated, 1)
        self.assertEqual(item.price_snapshot, Decimal("800.00"))
        self.assertFalse(item.metadata_snapshot.get("pricing_pending_branch"))
        self.assertEqual(order.final_amount, Decimal("800.00"))
        self.assertEqual(order.discount_amount, Decimal("0.00"))

        payment = payment_for_order(order)
        self.assertEqual(payment["collected_amount"], "800.00")
        self.assertEqual(payment["mrp"], "920.00")
        self.assertEqual(payment["discount_amount"], "120.00")
        self.assertEqual(payment["lines"][0]["mrp"], "920.00")
        self.assertEqual(payment["lines"][0]["discount_amount"], "120.00")
        self.assertEqual(payment["lines"][0]["collected_amount"], "800.00")

    def test_existing_booking_snapshot_is_not_overwritten(self):
        consultation, _, _, _, _, _ = _consultation_with_investigations(
            self.user, self.doc_profile, with_catalog=True, svc=self.svc
        )
        result = DiagnosticOrderCreationService.create_order_from_consultation(
            consultation=consultation,
            branch=self.branch,
            created_by=self.user,
        )
        order = result.order
        item = order.items.get()
        self.assertEqual(item.price_snapshot, Decimal("800.00"))
        self.assertFalse(item.metadata_snapshot.get("pricing_pending_branch"))

        updated = apply_pending_branch_pricing(order, self.branch)

        item.refresh_from_db()
        self.assertEqual(updated, 0)
        self.assertEqual(item.price_snapshot, Decimal("800.00"))
