"""Super Admin lab organisation, branch, pricing, import, and readiness."""

from __future__ import annotations

import uuid
from decimal import Decimal
from io import BytesIO

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from account.models import User
from account.services.super_admin_service import ensure_super_admin
from diagnostics_engine.models.catalog import DiagnosticCategory, DiagnosticServiceMaster
from diagnostics_engine.services.pricing_templates import constants as C
from diagnostics_engine.services.routing.routing_helpers import routable_lab_branches_queryset
from labs.choices.auth import LabType, LabUserRole, RegistrationStatus
from labs.choices.workflow import LabAssignmentStatus
from labs.models import BranchServicePricing, LabAddress, LabBranch, LabDocument, LabOrderAssignment, LabOrganization, LabUser
from labs.tests.support.workflow_factories import home_assignment

try:
    from business_audit.models import BusinessAudit
except Exception:  # pragma: no cover
    BusinessAudit = None


def _workbook_bytes(*, branch_code: str, rows: list[dict]) -> bytes:
    wb = Workbook()
    ws0 = wb.active
    ws0.title = C.METADATA_SHEET_NAME
    ws0.append(["Key", "Value"])
    ws0.append(["branch_code", branch_code])
    ws0.append(["template_version", C.TEMPLATE_VERSION])
    ws1 = wb.create_sheet(C.PRICING_SHEET_NAME)
    ws1.append(list(C.PRICING_HEADERS))
    for row in rows:
        ws1.append([row.get(header, "") for header in C.PRICING_HEADERS])
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


class SuperAdminLabManagementTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.super_admin, _ = ensure_super_admin(phone="9000000401", first_name="Super", last_name="Admin")
        token = str(RefreshToken.for_user(self.super_admin).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        suffix = uuid.uuid4().hex[:8]
        self.category = DiagnosticCategory.objects.create(name=f"LabCat{suffix}", code=f"LC-{suffix}")
        self.service = DiagnosticServiceMaster.objects.create(
            code=f"LAB-CBC-{suffix}",
            name="CBC Super Admin",
            category=self.category,
            sample_type="Blood",
            tat_hours_default=24,
        )

    def _org(self, name="City Lab", city="Pune", pincode="411001", **kwargs):
        suffix = uuid.uuid4().hex[:8]
        org = LabOrganization.objects.create(
            organization_name=name,
            display_name=name,
            organization_code=f"ORG-{suffix}",
            slug=f"lab-{suffix}",
            lab_type=LabType.PATHOLOGY_LAB,
            owner_name="Owner",
            primary_contact_number="9876543210",
            registration_status=kwargs.pop("registration_status", RegistrationStatus.PENDING),
            **kwargs,
        )
        branch = LabBranch.objects.create(
            organization=org,
            branch_name="Main",
            branch_code=f"BR-{suffix}",
            is_active=True,
            is_active_for_orders=False,
        )
        LabAddress.objects.create(
            branch=branch,
            address_line_1="1 Lab Road",
            city=city,
            state="Maharashtra",
            pincode=pincode,
        )
        return org, branch

    def _admin(self, org, branch, phone="9811100401", active=False):
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name="Lab",
            last_name="Admin",
            email=f"{phone}@example.com",
            is_active=active,
        )
        group, _ = Group.objects.get_or_create(name="labadmin")
        user.groups.add(group)
        LabUser.objects.create(
            user=user,
            organization=org,
            branch=branch,
            role=LabUserRole.ADMIN,
            is_primary_admin=True,
        )
        return user

    def _staff(self, phone, group_name):
        user = User.objects.create_user(
            username=phone,
            password="testpass123",
            first_name="Staff",
            last_name="User",
            is_active=True,
        )
        group, _ = Group.objects.get_or_create(name=group_name)
        user.groups.add(group)
        return user

    def test_list_search_filters_and_detail(self):
        pending, _ = self._org("Alpha Lab", city="Pune", pincode="411001")
        approved, _ = self._org(
            "Beta Lab",
            city="Mumbai",
            pincode="400001",
            registration_status=RegistrationStatus.APPROVED,
            is_verified=True,
            onboarding_completed=True,
        )
        listing = self.client.get("/api/superadmin/labs/", {"search": "Alpha", "city": "Pune", "pincode": "411001"})
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(listing.data["results"][0]["id"], str(pending.id))
        self.assertIn("counts", listing.data)

        detail = self.client.get(f"/api/superadmin/labs/{pending.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIn("operations", detail.data)
        self.assertIn("documents", detail.data)
        self.assertGreaterEqual(detail.data["operations"]["catalogue_total"], 1)

        missing = self.client.get("/api/superadmin/labs/00000000-0000-0000-0000-000000000001/")
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)

        approved_view = self.client.get("/api/superadmin/labs/", {"view": "approved"})
        self.assertTrue(any(row["id"] == str(approved.id) for row in approved_view.data["results"]))

    def test_approve_reject_activate_and_login_gate(self):
        org, branch = self._org("Approve Lab")
        admin = self._admin(org, branch, phone="9811100402", active=False)

        approve = self.client.post(f"/api/superadmin/labs/{org.id}/approve/", {}, format="json")
        self.assertEqual(approve.status_code, status.HTTP_200_OK)
        org.refresh_from_db()
        admin.refresh_from_db()
        self.assertEqual(org.registration_status, RegistrationStatus.APPROVED)
        self.assertTrue(org.is_verified)
        self.assertTrue(org.onboarding_completed)
        self.assertFalse(org.is_active_for_orders)
        self.assertTrue(admin.is_active)
        self.assertEqual(org.approved_by_id, self.super_admin.id)

        activate_too_soon = self.client.post(f"/api/superadmin/labs/{org.id}/activate/", {}, format="json")
        self.assertEqual(activate_too_soon.status_code, status.HTTP_200_OK)
        org.refresh_from_db()
        self.assertTrue(org.is_active_for_orders)

        deactivate = self.client.post(
            f"/api/superadmin/labs/{org.id}/deactivate/",
            {"reason": "Pause orders"},
            format="json",
        )
        self.assertEqual(deactivate.status_code, status.HTTP_200_OK)
        org.refresh_from_db()
        self.assertFalse(org.is_active_for_orders)
        self.assertEqual(org.registration_status, RegistrationStatus.APPROVED)

        pending, pending_branch = self._org("Reject Lab")
        reject = self.client.post(
            f"/api/superadmin/labs/{pending.id}/reject/",
            {"reason": "Incomplete"},
            format="json",
        )
        self.assertEqual(reject.status_code, status.HTTP_200_OK)
        pending.refresh_from_db()
        self.assertEqual(pending.registration_status, RegistrationStatus.REJECTED)

        blocked = self.client.post(f"/api/superadmin/labs/{pending.id}/activate/", {}, format="json")
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reject_disables_lab_admin_login(self):
        org, branch = self._org("Reject Login Lab")
        admin = self._admin(org, branch, phone="9811100410", active=True)
        reject = self.client.post(
            f"/api/superadmin/labs/{org.id}/reject/",
            {"reason": "Documents incomplete"},
            format="json",
        )
        self.assertEqual(reject.status_code, status.HTTP_200_OK)
        admin.refresh_from_db()
        self.assertFalse(admin.is_active)

    def test_document_reject_requires_reason(self):
        org, _ = self._org("Reject Doc Lab")
        document = LabDocument.objects.create(
            organization=org,
            document_type="LAB_LICENSE",
            file=SimpleUploadedFile("license.pdf", b"%PDF-1.4 lab", content_type="application/pdf"),
        )
        missing = self.client.post(
            f"/api/superadmin/labs/{org.id}/documents/{document.id}/review/",
            {"status": "rejected"},
            format="json",
        )
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)
        rejected = self.client.post(
            f"/api/superadmin/labs/{org.id}/documents/{document.id}/review/",
            {"status": "rejected", "reason": "Unreadable scan"},
            format="json",
        )
        self.assertEqual(rejected.status_code, status.HTTP_200_OK)
        document.refresh_from_db()
        self.assertFalse(document.is_verified)
        self.assertEqual(document.verification_notes, "Unreadable scan")

    def test_branch_deactivate_turns_off_order_receiving(self):
        org, branch = self._org(
            "Deactivate Branch Lab",
            registration_status=RegistrationStatus.APPROVED,
            is_verified=True,
            onboarding_completed=True,
            is_active_for_orders=True,
        )
        self.client.post(f"/api/superadmin/labs/branches/{branch.id}/activate/", {}, format="json")
        deactivate = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/deactivate/",
            {"reason": "Maintenance"},
            format="json",
        )
        self.assertEqual(deactivate.status_code, status.HTTP_200_OK)
        branch.refresh_from_db()
        self.assertFalse(branch.is_active_for_orders)
        org.refresh_from_db()
        self.assertTrue(org.is_active_for_orders)

    def test_document_review_and_stream(self):
        org, _ = self._org("Doc Lab")
        document = LabDocument.objects.create(
            organization=org,
            document_type="LAB_LICENSE",
            file=SimpleUploadedFile("license.pdf", b"%PDF-1.4 lab", content_type="application/pdf"),
        )
        preview = self.client.get(f"/api/superadmin/labs/{org.id}/documents/{document.id}/")
        self.assertEqual(preview.status_code, status.HTTP_200_OK)
        self.assertEqual(preview["Content-Type"], "application/pdf")
        detail = self.client.get(f"/api/superadmin/labs/{org.id}/")
        stored = detail.data["documents"][0]
        self.assertTrue(stored["storage_path"].startswith(f"labs/organizations/{org.id}/documents/"))
        self.assertTrue(stored["storage_path"].endswith(".pdf"))
        self.assertIn(stored["storage_path"], stored["file_url"])
        review = self.client.post(
            f"/api/superadmin/labs/{org.id}/documents/{document.id}/review/",
            {"status": "verified"},
            format="json",
        )
        self.assertEqual(review.status_code, status.HTTP_200_OK)
        document.refresh_from_db()
        self.assertTrue(document.is_verified)

    def test_branch_activation_does_not_depend_on_one_test_readiness(self):
        org, branch = self._org(
            "Ready Lab",
            registration_status=RegistrationStatus.APPROVED,
            is_verified=True,
            onboarding_completed=True,
            is_active_for_orders=False,
        )
        branch_activate = self.client.post(f"/api/superadmin/labs/branches/{branch.id}/activate/", {}, format="json")
        self.assertEqual(branch_activate.status_code, status.HTTP_200_OK)
        branch.refresh_from_db()
        self.assertTrue(branch.is_active_for_orders)
        self.assertFalse(routable_lab_branches_queryset().filter(id=branch.id).exists())

        org_activate = self.client.post(f"/api/superadmin/labs/{org.id}/activate/", {}, format="json")
        self.assertEqual(org_activate.status_code, status.HTTP_200_OK)
        self.assertTrue(routable_lab_branches_queryset().filter(id=branch.id).exists())

        readiness = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/readiness/",
            {"pincode": "411001", "tests": self.service.code, "home_collection": False},
            format="json",
        )
        self.assertEqual(readiness.status_code, status.HTTP_200_OK)
        self.assertFalse(readiness.data["ready"])
        branch.refresh_from_db()
        self.assertTrue(branch.is_active_for_orders)

    def test_catalogue_pricing_missing_and_versioned_update(self):
        org, branch = self._org("Price Lab")
        listing = self.client.get(f"/api/superadmin/labs/branches/{branch.id}/pricing/")
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        codes = {row["service_code"]: row["status"] for row in listing.data["results"]}
        self.assertEqual(codes[self.service.code], "missing")
        searched = self.client.get(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {"search": self.service.code},
        )
        self.assertEqual(searched.status_code, status.HTTP_200_OK)
        self.assertEqual([row["service_code"] for row in searched.data["results"]], [self.service.code])

        created = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {
                "service_id": str(self.service.id),
                "selling_price": "100.00",
                "cost_price": "60.00",
                "is_available": True,
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_200_OK)
        first = BranchServicePricing.objects.get(branch=branch, service=self.service, is_active=True)
        self.assertEqual(first.selling_price, Decimal("100.00"))

        updated = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {
                "service_id": str(self.service.id),
                "selling_price": "120.00",
                "cost_price": "70.00",
                "is_available": True,
            },
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(
            BranchServicePricing.objects.filter(branch=branch, service=self.service, is_active=True).count(),
            1,
        )
        self.assertEqual(
            BranchServicePricing.objects.filter(branch=branch, service=self.service).count(),
            2,
        )
        current = BranchServicePricing.objects.get(branch=branch, service=self.service, is_active=True)
        self.assertEqual(current.selling_price, Decimal("120.00"))
        history = self.client.get(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/{self.service.id}/history/"
        )
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history.data["results"]), 2)

        hide = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {"service_id": str(self.service.id), "is_available": False},
            format="json",
        )
        self.assertEqual(hide.status_code, status.HTTP_200_OK)
        current.refresh_from_db()
        self.assertFalse(current.is_available)
        self.assertTrue(current.is_active)

        history = self.client.get(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/{self.service.id}/history/"
        )
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertTrue(history.data["results"][0]["created_by"] or history.data["results"][0]["updated_by"])
        self.assertTrue(history.data["results"][0]["created_at"])
        self.assertIn("events", history.data)
        if BusinessAudit is not None:
            self.assertGreaterEqual(len(history.data["events"]), 1)
            self.assertTrue(history.data["events"][0]["actor"])

        listing = self.client.get(f"/api/superadmin/labs/branches/{branch.id}/pricing/", {"search": self.service.code})
        row = listing.data["results"][0]
        self.assertEqual(row["category_name"], self.category.name)
        self.assertEqual(row["sample_type"], "Blood")
        self.assertTrue(row["lab_department"])
        by_category = self.client.get(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {"search": self.category.name},
        )
        self.assertEqual([item["service_code"] for item in by_category.data["results"]], [self.service.code])

    def test_invalid_prices_and_cross_branch_isolation(self):
        org, branch_a = self._org("Isolation Lab")
        branch_b = LabBranch.objects.create(
            organization=org,
            branch_name="Second",
            branch_code=f"BR-B-{uuid.uuid4().hex[:8]}",
            is_active=True,
            is_active_for_orders=False,
        )
        LabAddress.objects.create(
            branch=branch_b,
            address_line_1="2 Lab Road",
            city="Pune",
            state="Maharashtra",
            pincode="411002",
        )
        invalid = self.client.post(
            f"/api/superadmin/labs/branches/{branch_a.id}/pricing/",
            {"service_id": str(self.service.id), "selling_price": "0", "cost_price": "10.00", "is_available": True},
            format="json",
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        negative_cost = self.client.post(
            f"/api/superadmin/labs/branches/{branch_a.id}/pricing/",
            {"service_id": str(self.service.id), "selling_price": "100.00", "cost_price": "-1", "is_available": True},
            format="json",
        )
        self.assertEqual(negative_cost.status_code, status.HTTP_400_BAD_REQUEST)
        saved = self.client.post(
            f"/api/superadmin/labs/branches/{branch_a.id}/pricing/",
            {"service_id": str(self.service.id), "selling_price": "110.00", "cost_price": "70.00", "is_available": True},
            format="json",
        )
        self.assertEqual(saved.status_code, status.HTTP_200_OK)
        other = self.client.get(f"/api/superadmin/labs/branches/{branch_b.id}/pricing/", {"search": self.service.code})
        self.assertEqual(other.data["results"][0]["status"], "missing")
        self.assertFalse(BranchServicePricing.objects.filter(branch=branch_b, service=self.service).exists())

    def test_deactivation_removes_branch_from_routing_without_cancelling_assignment(self):
        org, branch = self._org(
            "Routing Lab",
            registration_status=RegistrationStatus.APPROVED,
            is_verified=True,
            onboarding_completed=True,
            is_active_for_orders=True,
        )
        branch.is_active_for_orders = True
        branch.save(update_fields=["is_active_for_orders"])
        self.assertTrue(routable_lab_branches_queryset().filter(id=branch.id).exists())
        assignment, _ = home_assignment(branch, assignment_status=LabAssignmentStatus.ACCEPTED)

        self.client.post(
            f"/api/superadmin/labs/{org.id}/deactivate/",
            {"reason": "Pause routing"},
            format="json",
        )
        self.assertFalse(routable_lab_branches_queryset().filter(id=branch.id).exists())
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, LabAssignmentStatus.ACCEPTED)

        self.client.post(f"/api/superadmin/labs/{org.id}/activate/", {}, format="json")
        self.assertTrue(routable_lab_branches_queryset().filter(id=branch.id).exists())
        self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/deactivate/",
            {"reason": "Branch pause"},
            format="json",
        )
        self.assertFalse(routable_lab_branches_queryset().filter(id=branch.id).exists())
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, LabAssignmentStatus.ACCEPTED)
        self.assertEqual(LabOrderAssignment.objects.filter(id=assignment.id).count(), 1)

    def test_pricing_template_preview_import_and_duplicate_confirm(self):
        _, branch = self._org("Import Lab")
        template = self.client.get(f"/api/superadmin/labs/branches/{branch.id}/pricing/template/")
        self.assertEqual(template.status_code, status.HTTP_200_OK)

        content = _workbook_bytes(
            branch_code=branch.branch_code,
            rows=[
                {
                    "service_code": self.service.code,
                    "selling_price": 150,
                    "cost_price": 90,
                    "report_delivery_hours": 24,
                    "home_collection_supported": "FALSE",
                    "is_available": "TRUE",
                    "remarks": "",
                }
            ],
        )
        upload = SimpleUploadedFile(
            "pricing.xlsx",
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        preview = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/preview/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(preview.status_code, status.HTTP_200_OK)
        self.assertTrue(preview.data["ok"])
        self.assertFalse(BranchServicePricing.objects.filter(branch=branch, service=self.service).exists())

        confirm_upload = SimpleUploadedFile(
            "pricing.xlsx",
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        blocked = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/import/",
            {"file": confirm_upload, "preview_ok": "false", "file_hash": preview.data["file_hash"]},
            format="multipart",
        )
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)

        confirm_upload = SimpleUploadedFile(
            "pricing.xlsx",
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        imported = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/import/",
            {"file": confirm_upload, "preview_ok": "true", "file_hash": preview.data["file_hash"]},
            format="multipart",
        )
        self.assertEqual(imported.status_code, status.HTTP_200_OK)
        self.assertTrue(BranchServicePricing.objects.filter(branch=branch, service=self.service, is_active=True).exists())

        duplicate = SimpleUploadedFile(
            "pricing.xlsx",
            content,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        again = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/import/",
            {"file": duplicate, "preview_ok": "true", "file_hash": preview.data["file_hash"]},
            format="multipart",
        )
        if BusinessAudit is not None:
            self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

        bad = SimpleUploadedFile("pricing.csv", b"nope", content_type="text/csv")
        invalid = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/preview/",
            {"file": bad},
            format="multipart",
        )
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)

        csv_body = (
            "service_code,selling_price,cost_price,report_delivery_hours,"
            "home_collection_supported,is_available,remarks\n"
            f"{self.service.code},160,95,24,FALSE,TRUE,\n"
        ).encode("utf-8")
        csv_preview = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/preview/",
            {"file": SimpleUploadedFile("pricing.csv", csv_body, content_type="text/csv")},
            format="multipart",
        )
        self.assertEqual(csv_preview.status_code, status.HTTP_200_OK)
        self.assertTrue(csv_preview.data["ok"])
        csv_imported = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/import/",
            {
                "file": SimpleUploadedFile("pricing.csv", csv_body, content_type="text/csv"),
                "preview_ok": "true",
                "file_hash": csv_preview.data["file_hash"],
            },
            format="multipart",
        )
        self.assertEqual(csv_imported.status_code, status.HTTP_200_OK)
        priced = BranchServicePricing.objects.get(branch=branch, service=self.service, is_active=True)
        self.assertEqual(priced.selling_price, Decimal("160.00"))

        mismatch = _workbook_bytes(
            branch_code="OTHER",
            rows=[
                {
                    "service_code": self.service.code,
                    "selling_price": 150,
                    "cost_price": 90,
                    "is_available": "TRUE",
                }
            ],
        )
        wrong = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/preview/",
            {
                "file": SimpleUploadedFile(
                    "pricing.xlsx",
                    mismatch,
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            format="multipart",
        )
        self.assertEqual(wrong.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("belongs to", wrong.data["error"])
        self.assertIn(branch.branch_code, wrong.data["error"])

        hash_preview = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/preview/",
            {
                "file": SimpleUploadedFile(
                    "pricing.xlsx",
                    content,
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            format="multipart",
        )
        self.assertEqual(hash_preview.status_code, status.HTTP_200_OK)
        other_content = _workbook_bytes(
            branch_code=branch.branch_code,
            rows=[
                {
                    "service_code": self.service.code,
                    "selling_price": 170,
                    "cost_price": 90,
                    "is_available": "TRUE",
                }
            ],
        )
        mismatch_hash = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/import/",
            {
                "file": SimpleUploadedFile(
                    "pricing.xlsx",
                    other_content,
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ),
                "preview_ok": "true",
                "file_hash": hash_preview.data["file_hash"],
            },
            format="multipart",
        )
        self.assertEqual(mismatch_hash.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("does not match", mismatch_hash.data["error"])

    def test_branch_address_and_operations_update(self):
        _, branch = self._org("Edit Branch Lab")
        detail = self.client.get(f"/api/superadmin/labs/branches/{branch.id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIn("opening_time", detail.data)
        self.assertIn("emergency_collection_available", detail.data)
        self.assertIn("accepts_online_orders", detail.data)
        updated = self.client.patch(
            f"/api/superadmin/labs/branches/{branch.id}/",
            {
                "address_line_1": "99 Updated Road",
                "address_line_2": "Floor 2",
                "landmark": "Near park",
                "city": "Mumbai",
                "state": "Maharashtra",
                "pincode": "400001",
                "country": "India",
                "opening_time": "08:00",
                "closing_time": "20:00",
                "home_collection_available": True,
                "walk_in_collection_available": True,
                "emergency_collection_available": True,
                "home_collection_radius_km": 15,
                "report_delivery_hours": 18,
                "accepts_online_orders": False,
                "is_active_for_orders": True,
            },
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["address"]["address_line_1"], "99 Updated Road")
        self.assertEqual(updated.data["address"]["city"], "Mumbai")
        self.assertEqual(updated.data["opening_time"], "08:00:00")
        self.assertTrue(updated.data["home_collection_available"])
        self.assertTrue(updated.data["emergency_collection_available"])
        self.assertEqual(updated.data["home_collection_radius_km"], 15)
        self.assertEqual(updated.data["report_delivery_hours"], 18)
        self.assertFalse(updated.data["accepts_online_orders"])
        branch.refresh_from_db()
        self.assertFalse(branch.is_active_for_orders)

    def test_readiness_incomplete_is_never_ready(self):
        _, branch = self._org("Validate Lab")
        missing = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/readiness/",
            {"pincode": "", "tests": self.service.code},
            format="json",
        )
        self.assertEqual(missing.status_code, status.HTTP_400_BAD_REQUEST)

        result = self.client.post(
            f"/api/superadmin/labs/branches/{branch.id}/readiness/",
            {"pincode": "411001", "tests": "UNKNOWN-TEST", "home_collection": False},
            format="json",
        )
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertFalse(result.data["ready"])

    def test_labadmin_cannot_call_super_admin_labs(self):
        staff = self._staff("9000000409", "labadmin")
        token = str(RefreshToken.for_user(staff).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = self.client.get("/api/superadmin/labs/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_page_params_and_missing_document_are_handled(self):
        org, branch = self._org("Page Lab")
        listing = self.client.get("/api/superadmin/labs/", {"page": "abc", "page_size": "nope"})
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual(listing.data["page"], 1)
        self.assertEqual(listing.data["page_size"], 20)
        branches = self.client.get("/api/superadmin/labs/branches/", {"page": "-2", "page_size": "xyz"})
        self.assertEqual(branches.status_code, status.HTTP_200_OK)
        self.assertEqual(branches.data["page"], 1)
        pricing = self.client.get(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {"page": "bad", "page_size": "bad"},
        )
        self.assertEqual(pricing.status_code, status.HTTP_200_OK)
        self.assertEqual(pricing.data["page"], 1)
        missing = self.client.get(f"/api/superadmin/labs/{org.id}/documents/{uuid.uuid4()}/")
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(missing.data["error"], "Document not found.")
        missing_review = self.client.post(
            f"/api/superadmin/labs/{org.id}/documents/{uuid.uuid4()}/review/",
            {"status": "verified"},
            format="json",
        )
        self.assertEqual(missing_review.status_code, status.HTTP_404_NOT_FOUND)

    def test_sample_type_none_string_is_hidden(self):
        _, branch = self._org("Sample Lab")
        self.service.sample_type = "None"
        self.service.save(update_fields=["sample_type"])
        listing = self.client.get(
            f"/api/superadmin/labs/branches/{branch.id}/pricing/",
            {"search": self.service.code},
        )
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertIsNone(listing.data["results"][0]["sample_type"])
