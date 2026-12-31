"""Super Admin lab organisation, branch, pricing, import, and readiness management."""

from __future__ import annotations

import csv
import hashlib
import io
import mimetypes
import tempfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404
from django.utils import timezone
from openpyxl import Workbook

from diagnostics_engine.models.catalog import DiagnosticServiceMaster
from diagnostics_engine.services.pricing_templates import constants as C
from diagnostics_engine.services.pricing_templates.constants import resolve_lab_department
from diagnostics_engine.services.pricing_templates.excel_utils import normalize_header
from diagnostics_engine.services.pricing_templates.generator import build_lab_pricing_workbook
from diagnostics_engine.services.pricing_templates.importer import import_lab_pricing
from diagnostics_engine.services.routing.lab_onboarding_validator import LabOnboardingValidator
from diagnostics_engine.services.routing.routing_helpers import routable_lab_branches_queryset
from labs.choices.auth import LabUserRole, RegistrationStatus
from labs.models import BranchServicePricing, LabAddress, LabBranch, LabDocument, LabOrganization, LabUser
from labs.services.branch_service_pricing import apply_branch_service_pricing

try:
    from business_audit.models import BusinessAudit
    from business_audit.services.business_audit_service import BusinessAuditService
except Exception:  # pragma: no cover
    BusinessAudit = None
    BusinessAuditService = None


MAX_UPLOAD_BYTES = 12 * 1024 * 1024
VIEW_FILTERS = {
    "all": Q(),
    "pending": Q(registration_status=RegistrationStatus.PENDING),
    "under_review": Q(registration_status=RegistrationStatus.UNDER_REVIEW),
    "approved": Q(registration_status=RegistrationStatus.APPROVED),
    "rejected": Q(registration_status=RegistrationStatus.REJECTED),
    "inactive": Q(is_active_for_orders=False),
    "active": Q(is_active_for_orders=True),
}


def _audit(
    action: str,
    resource_id: str,
    actor,
    remarks: str = "",
    state_before: str = "",
    state_after: str = "",
    payload: dict | None = None,
    organization_id: str | None = None,
) -> None:
    if BusinessAuditService is None:
        return
    try:
        BusinessAuditService.record(
            action="workflow.completed",
            event=action,
            workflow_type="Marketplace",
            workflow_instance_id=resource_id,
            category="Marketplace",
            domain="superadmin",
            service="lab_admin",
            operation=action,
            resource_type="Workflow",
            resource_id=resource_id,
            organization_id=organization_id or resource_id,
            status="Completed",
            outcome="Success",
            actor_type="Admin",
            user_id=str(actor.id) if actor else None,
            remarks=remarks,
            state_before=state_before or None,
            state_after=state_after or None,
            payload=payload,
            validate_references=False,
        )
    except Exception:
        pass


def _param(params, key: str) -> str:
    value = params.get(key) if params is not None else None
    if isinstance(value, (list, tuple)):
        value = value[-1] if value else ""
    return str(value or "").strip()


def _related(row, name):
    try:
        return getattr(row, name)
    except Exception:
        return None


def _user_name(user) -> str | None:
    if user is None:
        return None
    return f"{user.first_name} {user.last_name}".strip() or user.username


def _last_audit(event: str, resource_id: str) -> dict | None:
    if BusinessAudit is None:
        return None
    row = BusinessAudit.objects.filter(event=event, resource_id=str(resource_id)).order_by("-created_at").first()
    if row is None:
        return None
    return {
        "at": row.created_at.isoformat() if row.created_at else None,
        "remarks": row.remarks,
        "state_after": row.state_after,
        "details": row.new_value,
    }


def catalogue_queryset():
    return DiagnosticServiceMaster.objects.filter(is_active=True, deleted_at__isnull=True).select_related(
        "category", "category__parent"
    )


def branch_operational_counts(branch: LabBranch) -> dict:
    today = timezone.now().date()
    catalogue_ids = set(catalogue_queryset().values_list("id", flat=True))
    active_rows = list(
        BranchServicePricing.objects.filter(
            branch=branch,
            is_deleted=False,
            is_active=True,
            service_id__in=catalogue_ids,
        )
    )
    priced_ids = {row.service_id for row in active_rows}
    unavailable = sum(1 for row in active_rows if not row.is_available)
    expired = sum(
        1
        for row in active_rows
        if row.valid_from > today or (row.valid_to is not None and row.valid_to < today)
    )
    last_import = _last_audit("lab.pricing_imported", str(branch.id))
    last_readiness = _last_audit("lab.readiness_checked", str(branch.id))
    return {
        "catalogue_total": len(catalogue_ids),
        "priced_active": len(priced_ids),
        "unpriced": max(len(catalogue_ids) - len(priced_ids), 0),
        "unavailable": unavailable,
        "expired": expired,
        "can_receive_new_orders": routable_lab_branches_queryset().filter(id=branch.id).exists(),
        "last_pricing_import_at": last_import["at"] if last_import else None,
        "last_readiness": last_readiness,
    }


def organisation_operational_counts(org: LabOrganization) -> dict:
    branches = list(org.branches.filter(is_deleted=False))
    totals = {
        "catalogue_total": catalogue_queryset().count(),
        "priced_active": 0,
        "unpriced": 0,
        "unavailable": 0,
        "expired": 0,
        "can_receive_new_orders": False,
        "last_pricing_import_at": None,
        "last_readiness": None,
        "branch_count": len(branches),
    }
    latest_import = None
    latest_ready = None
    for branch in branches:
        counts = branch_operational_counts(branch)
        totals["priced_active"] += counts["priced_active"]
        totals["unpriced"] += counts["unpriced"]
        totals["unavailable"] += counts["unavailable"]
        totals["expired"] += counts["expired"]
        totals["can_receive_new_orders"] = totals["can_receive_new_orders"] or counts["can_receive_new_orders"]
        if counts["last_pricing_import_at"] and (
            latest_import is None or counts["last_pricing_import_at"] > latest_import
        ):
            latest_import = counts["last_pricing_import_at"]
        if counts["last_readiness"] and (
            latest_ready is None or (counts["last_readiness"].get("at") or "") > (latest_ready.get("at") or "")
        ):
            latest_ready = counts["last_readiness"]
    totals["last_pricing_import_at"] = latest_import
    totals["last_readiness"] = latest_ready
    return totals


def organisation_queryset(params) -> LabOrganization:
    view = _param(params, "view") or "all"
    qs = LabOrganization.objects.filter(is_deleted=False).select_related("approved_by").prefetch_related(
        "branches",
        "branches__address",
        "documents",
        "lab_users",
        "lab_users__user",
    )
    qs = qs.filter(VIEW_FILTERS.get(view, Q()))
    search = _param(params, "search")
    if search:
        qs = qs.filter(
            Q(organization_name__icontains=search)
            | Q(display_name__icontains=search)
            | Q(organization_code__icontains=search)
            | Q(branches__address__city__icontains=search)
            | Q(branches__address__pincode__icontains=search)
        ).distinct()
    city = _param(params, "city")
    if city:
        qs = qs.filter(branches__address__city__iexact=city).distinct()
    pincode = _param(params, "pincode")
    if pincode:
        qs = qs.filter(branches__address__pincode=pincode).distinct()
    status = _param(params, "status")
    if status:
        qs = qs.filter(registration_status=status)
    ordering = _param(params, "ordering") or "-created_at"
    if ordering.lstrip("-") not in {"created_at", "organization_name", "registration_status"}:
        ordering = "-created_at"
    return qs.order_by(ordering)


def branch_queryset(params) -> LabBranch:
    qs = LabBranch.objects.filter(is_deleted=False).select_related("organization", "address")
    org_id = _param(params, "organization_id")
    if org_id:
        qs = qs.filter(organization_id=org_id)
    search = _param(params, "search")
    if search:
        qs = qs.filter(
            Q(branch_name__icontains=search)
            | Q(branch_code__icontains=search)
            | Q(organization__organization_name__icontains=search)
            | Q(address__city__icontains=search)
            | Q(address__pincode__icontains=search)
        )
    city = _param(params, "city")
    if city:
        qs = qs.filter(address__city__iexact=city)
    pincode = _param(params, "pincode")
    if pincode:
        qs = qs.filter(address__pincode=pincode)
    view = _param(params, "view") or "all"
    if view == "active":
        qs = qs.filter(is_active=True, is_active_for_orders=True)
    elif view == "inactive":
        qs = qs.filter(Q(is_active=False) | Q(is_active_for_orders=False))
    return qs.order_by("branch_name")


def _primary_address(org: LabOrganization):
    branch = org.branches.filter(is_deleted=False).select_related("address").order_by("-is_primary_branch").first()
    return _related(branch, "address") if branch else None


def _admin_payload(org: LabOrganization) -> dict | None:
    lab_user = (
        org.lab_users.filter(is_deleted=False)
        .select_related("user")
        .order_by("-is_primary_admin")
        .first()
    )
    if lab_user is None:
        return None
    user = lab_user.user
    return {
        "id": str(lab_user.id),
        "name": _user_name(user),
        "mobile": user.username,
        "email": user.email,
        "role": lab_user.role,
        "user_is_active": user.is_active,
        "is_primary_admin": lab_user.is_primary_admin,
    }


def serialize_org_list_row(row: LabOrganization) -> dict:
    address = _primary_address(row)
    admin = _admin_payload(row)
    return {
        "id": str(row.id),
        "code": row.organization_code,
        "name": row.display_name or row.organization_name,
        "organization_name": row.organization_name,
        "lab_type": row.lab_type,
        "city": getattr(address, "city", None),
        "pincode": getattr(address, "pincode", None),
        "primary_contact": row.primary_contact_number,
        "email": row.support_email,
        "status": row.registration_status,
        "is_verified": row.is_verified,
        "onboarding_completed": row.onboarding_completed,
        "is_active": row.is_active,
        "is_active_for_orders": row.is_active_for_orders,
        "registered_at": row.created_at.isoformat() if row.created_at else None,
        "admin_name": admin["name"] if admin else None,
        "has_admin": bool(admin),
        "document_count": row.documents.filter(is_deleted=False).count(),
        "unverified_documents": row.documents.filter(is_deleted=False, is_verified=False).count(),
    }


def live_counts(params=None) -> dict:
    params = params or {}
    base_params = {key: value for key, value in dict(params).items() if key != "view"}

    def count_for(view):
        return organisation_queryset({**base_params, "view": view}).count()

    return {
        "total": count_for("all"),
        "pending": count_for("pending"),
        "approved": count_for("approved"),
        "rejected": count_for("rejected"),
        "active": count_for("active"),
        "inactive": count_for("inactive"),
    }


def _document_storage_path(doc: LabDocument) -> str:
    if not doc.file:
        return ""
    return str(doc.file.name or "").replace("\\", "/")


def serialize_document(doc: LabDocument) -> dict:
    storage_path = _document_storage_path(doc)
    return {
        "id": str(doc.id),
        "document_type": doc.document_type,
        "document_number": doc.document_number,
        "expiry_date": doc.expiry_date.isoformat() if doc.expiry_date else None,
        "is_verified": doc.is_verified,
        "verification_notes": doc.verification_notes,
        "verified_by": _user_name(doc.verified_by),
        "verified_at": doc.verified_at.isoformat() if doc.verified_at else None,
        "has_file": bool(storage_path),
        "storage_path": storage_path or None,
        "file_url": doc.file.url if storage_path else None,
    }


def serialize_branch_list_row(row: LabBranch) -> dict:
    address = _related(row, "address")
    return {
        "id": str(row.id),
        "organization_id": str(row.organization_id),
        "organization_name": row.organization.display_name or row.organization.organization_name,
        "branch_name": row.branch_name,
        "branch_code": row.branch_code,
        "city": getattr(address, "city", None),
        "pincode": getattr(address, "pincode", None),
        "is_active": row.is_active,
        "is_active_for_orders": row.is_active_for_orders,
        "is_primary_branch": row.is_primary_branch,
        "organization_status": row.organization.registration_status,
    }


def serialize_org_detail(row: LabOrganization) -> dict:
    return {
        **serialize_org_list_row(row),
        "owner_name": row.owner_name,
        "owner_designation": row.owner_designation,
        "registration_number": row.registration_number,
        "license_number": row.license_number,
        "pan_number": row.pan_number,
        "gst_number": row.gst_number,
        "alternate_contact_number": row.alternate_contact_number,
        "website": row.website,
        "home_collection_available": row.home_collection_available,
        "walk_in_collection_available": row.walk_in_collection_available,
        "rejection_reason": row.rejection_reason,
        "approved_by": _user_name(row.approved_by),
        "approved_at": row.approved_at.isoformat() if row.approved_at else None,
        "admin": _admin_payload(row),
        "documents": [serialize_document(doc) for doc in row.documents.filter(is_deleted=False)],
        "branches": [serialize_branch_list_row(branch) for branch in row.branches.filter(is_deleted=False)],
        "operations": organisation_operational_counts(row),
    }


def serialize_branch_detail(row: LabBranch) -> dict:
    address = _related(row, "address")
    return {
        **serialize_branch_list_row(row),
        "home_collection_available": row.home_collection_available,
        "walk_in_collection_available": row.walk_in_collection_available,
        "emergency_collection_available": row.emergency_collection_available,
        "accepts_online_orders": row.accepts_online_orders,
        "opening_time": row.opening_time.isoformat() if row.opening_time else None,
        "closing_time": row.closing_time.isoformat() if row.closing_time else None,
        "home_collection_radius_km": row.home_collection_radius_km,
        "report_delivery_hours": row.report_delivery_hours,
        "organization_is_active_for_orders": row.organization.is_active_for_orders,
        "organization_is_verified": row.organization.is_verified,
        "organization_onboarding_completed": row.organization.onboarding_completed,
        "address": (
            {
                "address_line_1": address.address_line_1,
                "address_line_2": address.address_line_2,
                "landmark": address.landmark,
                "city": address.city,
                "state": address.state,
                "pincode": address.pincode,
                "country": address.country,
            }
            if address
            else None
        ),
        "operations": branch_operational_counts(row),
    }


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return None
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _parse_time(value):
    if value in (None, ""):
        return None
    text = str(value).strip()
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(text, fmt).time()
        except ValueError:
            continue
    raise ValueError("Opening and closing times must use HH:MM.")


def _parse_positive_int(value, field, *, allow_zero=True):
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a whole number.") from exc
    if number < 0 or (number == 0 and not allow_zero):
        raise ValueError(f"{field} must be a positive whole number.")
    return number


@transaction.atomic
def update_branch_details(row, actor, payload: dict) -> dict:
    branch = LabBranch.objects.select_for_update().select_related("organization").get(pk=row.pk)
    address = LabAddress.objects.select_for_update().filter(branch=branch).first()
    if address is None:
        address = LabAddress(branch=branch, address_line_1="", city="", state="", pincode="")

    address_fields = (
        "address_line_1",
        "address_line_2",
        "landmark",
        "city",
        "state",
        "pincode",
        "country",
    )
    for field in address_fields:
        if field not in payload:
            continue
        value = payload.get(field)
        if field in {"address_line_2", "landmark"}:
            setattr(address, field, (str(value).strip() or None) if value is not None else None)
        else:
            text = str(value or "").strip()
            if field in {"address_line_1", "city", "state", "pincode"} and not text:
                raise ValueError(f"{field} is required.")
            setattr(address, field, text or getattr(address, field))
    if not address.address_line_1 or not address.city or not address.state or not address.pincode:
        raise ValueError("Address line, city, state, and pincode are required.")
    address.save()

    if "opening_time" in payload:
        branch.opening_time = _parse_time(payload.get("opening_time"))
    if "closing_time" in payload:
        branch.closing_time = _parse_time(payload.get("closing_time"))
    for field in (
        "home_collection_available",
        "walk_in_collection_available",
        "emergency_collection_available",
        "accepts_online_orders",
    ):
        if field in payload:
            parsed = _as_bool(payload.get(field))
            if parsed is None:
                raise ValueError(f"{field} must be true or false.")
            setattr(branch, field, parsed)
    if "home_collection_radius_km" in payload:
        branch.home_collection_radius_km = _parse_positive_int(
            payload.get("home_collection_radius_km"), "home_collection_radius_km"
        )
    if "report_delivery_hours" in payload:
        branch.report_delivery_hours = _parse_positive_int(
            payload.get("report_delivery_hours"), "report_delivery_hours", allow_zero=False
        )
    branch.save()
    _audit(
        "lab.branch_updated",
        str(branch.id),
        actor,
        remarks="Branch address and operations updated",
        organization_id=str(branch.organization_id),
    )
    branch.refresh_from_db()
    return serialize_branch_detail(get_branch(branch.id))


def get_organisation(org_id):
    return organisation_queryset({}).filter(id=org_id).first()


def get_branch(branch_id):
    return branch_queryset({}).filter(id=branch_id).first()


def get_document(org, document_id):
    return LabDocument.objects.filter(organization=org, id=document_id, is_deleted=False).first()


def stream_document(org, document_id, action="preview"):
    document = get_document(org, document_id)
    storage_path = _document_storage_path(document) if document is not None else ""
    if document is None or not storage_path:
        raise Http404("Document not found.")
    try:
        exists = default_storage.exists(storage_path)
    except Exception as exc:
        raise Http404("Document not found.") from exc
    if not exists:
        raise Http404("Document not found.")
    filename = Path(storage_path).name
    content_type, _ = mimetypes.guess_type(filename)
    try:
        file_handle = default_storage.open(storage_path, "rb")
    except Exception as exc:
        raise Http404("Document not found.") from exc
    return FileResponse(
        file_handle,
        as_attachment=(action == "download"),
        filename=filename,
        content_type=content_type or "application/octet-stream",
    )


def _lab_admin_users(org: LabOrganization):
    return LabUser.objects.filter(
        organization=org,
        is_deleted=False,
        role=LabUserRole.ADMIN,
    ).select_related("user")


@transaction.atomic
def approve_organisation(row, actor) -> None:
    org = LabOrganization.objects.select_for_update().get(pk=row.pk)
    if org.registration_status not in {RegistrationStatus.PENDING, RegistrationStatus.UNDER_REVIEW}:
        raise ValueError("Only a pending lab can be approved.")
    before = org.registration_status
    org.registration_status = RegistrationStatus.APPROVED
    org.is_verified = True
    org.onboarding_completed = True
    org.rejection_reason = None
    org.approved_by = actor
    org.approved_at = timezone.now()
    org.save(
        update_fields=[
            "registration_status",
            "is_verified",
            "onboarding_completed",
            "rejection_reason",
            "approved_by",
            "approved_at",
            "updated_at",
        ]
    )
    for lab_user in _lab_admin_users(org):
        if not lab_user.user.is_active:
            lab_user.user.is_active = True
            lab_user.user.save(update_fields=["is_active"])
    _audit("lab.approved", str(org.id), actor, state_before=before, state_after=RegistrationStatus.APPROVED)


@transaction.atomic
def reject_organisation(row, actor, reason: str) -> None:
    if not reason:
        raise ValueError("Rejection reason is required.")
    org = LabOrganization.objects.select_for_update().get(pk=row.pk)
    if org.registration_status not in {RegistrationStatus.PENDING, RegistrationStatus.UNDER_REVIEW}:
        raise ValueError("Only a pending lab can be rejected.")
    before = org.registration_status
    org.registration_status = RegistrationStatus.REJECTED
    org.is_verified = False
    org.onboarding_completed = False
    org.is_active_for_orders = False
    org.rejection_reason = reason
    org.approved_by = actor
    org.approved_at = timezone.now()
    org.save(
        update_fields=[
            "registration_status",
            "is_verified",
            "onboarding_completed",
            "is_active_for_orders",
            "rejection_reason",
            "approved_by",
            "approved_at",
            "updated_at",
        ]
    )
    for lab_user in _lab_admin_users(org):
        if lab_user.user.is_active:
            lab_user.user.is_active = False
            lab_user.user.save(update_fields=["is_active"])
    _audit("lab.rejected", str(org.id), actor, reason, state_before=before, state_after=RegistrationStatus.REJECTED)


def _require_approved(org: LabOrganization) -> None:
    if (
        org.registration_status != RegistrationStatus.APPROVED
        or not org.is_verified
        or not org.onboarding_completed
    ):
        raise ValueError("Only an approved, verified, onboarding-complete lab can change order receiving.")


@transaction.atomic
def activate_organisation(row, actor) -> None:
    org = LabOrganization.objects.select_for_update().get(pk=row.pk)
    _require_approved(org)
    if org.is_active and org.is_active_for_orders:
        raise ValueError("Lab order receiving is already active.")
    before = "active" if org.is_active_for_orders else "inactive"
    org.is_active = True
    org.is_active_for_orders = True
    org.save(update_fields=["is_active", "is_active_for_orders", "updated_at"])
    _audit("lab.activated", str(org.id), actor, state_before=before, state_after="active")


@transaction.atomic
def deactivate_organisation(row, actor, reason: str) -> None:
    if not reason:
        raise ValueError("Deactivation reason is required.")
    org = LabOrganization.objects.select_for_update().get(pk=row.pk)
    _require_approved(org)
    if not org.is_active_for_orders:
        raise ValueError("Lab order receiving is already inactive.")
    org.is_active_for_orders = False
    org.save(update_fields=["is_active_for_orders", "updated_at"])
    _audit("lab.deactivated", str(org.id), actor, reason, state_before="active", state_after="inactive")


@transaction.atomic
def activate_branch(row, actor) -> None:
    branch = LabBranch.objects.select_for_update().select_related("organization").get(pk=row.pk)
    _require_approved(branch.organization)
    if branch.is_active and branch.is_active_for_orders:
        raise ValueError("Branch order receiving is already active.")
    branch.is_active = True
    branch.is_active_for_orders = True
    branch.save(update_fields=["is_active", "is_active_for_orders", "updated_at"])
    _audit(
        "lab.branch_activated",
        str(branch.id),
        actor,
        state_before="inactive",
        state_after="active",
        organization_id=str(branch.organization_id),
    )


@transaction.atomic
def deactivate_branch(row, actor, reason: str) -> None:
    if not reason:
        raise ValueError("Deactivation reason is required.")
    branch = LabBranch.objects.select_for_update().select_related("organization").get(pk=row.pk)
    _require_approved(branch.organization)
    if not branch.is_active_for_orders:
        raise ValueError("Branch order receiving is already inactive.")
    branch.is_active_for_orders = False
    branch.save(update_fields=["is_active_for_orders", "updated_at"])
    _audit(
        "lab.branch_deactivated",
        str(branch.id),
        actor,
        reason,
        state_before="active",
        state_after="inactive",
        organization_id=str(branch.organization_id),
    )


@transaction.atomic
def review_document(org, actor, document_id, status_value: str, reason: str = "") -> None:
    document = LabDocument.objects.select_for_update().filter(organization=org, id=document_id, is_deleted=False).first()
    if document is None:
        raise Http404("Document not found.")
    if status_value not in {"verified", "rejected"}:
        raise ValueError("Invalid document status.")
    if status_value == "rejected" and not reason:
        raise ValueError("A document rejection reason is required.")
    document.is_verified = status_value == "verified"
    document.verification_notes = reason or None
    document.verified_by = actor
    document.verified_at = timezone.now()
    document.save(update_fields=["is_verified", "verification_notes", "verified_by", "verified_at", "updated_at"])
    _audit(
        "lab.document_reviewed",
        str(document.id),
        actor,
        reason,
        state_after=status_value,
        organization_id=str(org.id),
    )


def _pricing_status(row: BranchServicePricing | None, today: date) -> str:
    if row is None:
        return "missing"
    if row.valid_from > today or (row.valid_to is not None and row.valid_to < today):
        return "expired"
    if not row.is_available:
        return "unavailable"
    if not row.is_active:
        return "inactive"
    return "priced"


def _clean_catalogue_text(value) -> str | None:
    text = str(value or "").strip()
    if not text or text.lower() in {"none", "null"}:
        return None
    return text


def _catalogue_reference(service) -> dict:
    category = getattr(service, "category", None)
    category_name = _clean_catalogue_text(getattr(category, "name", None))
    parent = getattr(category, "parent", None) if category is not None else None
    return {
        "category_name": category_name,
        "sample_type": _clean_catalogue_text(service.sample_type),
        "lab_department": resolve_lab_department(
            category_name or "",
            parent_name=getattr(parent, "name", None),
        ),
    }


def serialize_pricing_row(service, pricing: BranchServicePricing | None, today: date) -> dict:
    return {
        "service_id": str(service.id),
        "service_code": service.code,
        "service_name": service.name,
        **_catalogue_reference(service),
        "status": _pricing_status(pricing, today),
        "pricing_id": str(pricing.id) if pricing else None,
        "selling_price": str(pricing.selling_price) if pricing else None,
        "cost_price": str(pricing.cost_price) if pricing and pricing.cost_price is not None else None,
        "report_delivery_hours": pricing.report_delivery_hours if pricing else service.tat_hours_default,
        "home_collection_supported": pricing.home_collection_supported if pricing else service.home_collection_possible,
        "is_available": pricing.is_available if pricing else None,
        "is_active": pricing.is_active if pricing else None,
        "valid_from": pricing.valid_from.isoformat() if pricing else None,
        "valid_to": pricing.valid_to.isoformat() if pricing and pricing.valid_to else None,
    }


def branch_pricing_catalogue(branch: LabBranch, params) -> dict:
    today = timezone.now().date()
    services = catalogue_queryset().order_by("name")
    search = _param(params, "search").lower()
    pricing_map = {
        row.service_id: row
        for row in BranchServicePricing.objects.filter(branch=branch, is_deleted=False, is_active=True)
    }
    status_filter = _param(params, "status")
    rows = []
    for service in services:
        payload = serialize_pricing_row(service, pricing_map.get(service.id), today)
        if search and not any(
            search in (value or "").lower()
            for value in (
                payload["service_name"],
                payload["service_code"],
                payload["sample_type"],
                payload["category_name"],
                payload["lab_department"],
            )
        ):
            continue
        if status_filter and payload["status"] != status_filter:
            continue
        rows.append(payload)
    try:
        page = max(int(_param(params, "page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = min(max(int(_param(params, "page_size") or 50), 1), 200)
    except (TypeError, ValueError):
        page_size = 50
    start = (page - 1) * page_size
    return {
        "count": len(rows),
        "page": page,
        "page_size": page_size,
        "results": rows[start : start + page_size],
        "missing": [row for row in rows if row["status"] == "missing"],
        "operations": branch_operational_counts(branch),
    }


def _parse_date(value):
    if not value:
        return None
    return date.fromisoformat(str(value))


@transaction.atomic
def update_branch_pricing(branch, actor, payload: dict) -> dict:
    service_id = payload.get("service_id")
    service_code = (payload.get("service_code") or "").strip()
    service = None
    if service_id:
        service = catalogue_queryset().filter(id=service_id).first()
    elif service_code:
        service = catalogue_queryset().filter(code=service_code).first()
    if service is None:
        raise ValueError("Diagnostic test not found.")
    try:
        selling = payload.get("selling_price")
        cost = payload.get("cost_price")
        selling_value = Decimal(str(selling)) if selling not in (None, "") else None
        cost_value = Decimal(str(cost)) if cost not in (None, "") else None
        if selling_value is not None and selling_value <= 0:
            raise ValueError("Selling price must be positive.")
        if cost_value is not None and cost_value < 0:
            raise ValueError("cost_price must be >= 0")
        if selling_value is not None and cost_value is not None and selling_value < cost_value:
            raise ValueError("selling_price must be >= cost_price")
    except (InvalidOperation, TypeError) as exc:
        raise ValueError("Invalid price.") from exc
    is_available = payload.get("is_available")
    if isinstance(is_available, str):
        is_available = is_available.strip().lower() in {"1", "true", "yes", "y"}
    outcome, row, history = apply_branch_service_pricing(
        branch,
        service,
        selling_price=selling if selling not in (None, "") else None,
        cost_price=cost if cost not in (None, "") else None,
        report_delivery_hours=payload.get("report_delivery_hours"),
        home_collection_supported=payload.get("home_collection_supported"),
        is_available=is_available,
        valid_from=_parse_date(payload.get("valid_from")),
        valid_to=_parse_date(payload.get("valid_to")) if "valid_to" in payload else None,
        remarks=payload.get("remarks"),
        actor=actor,
    )
    if outcome in {"created", "updated", "deactivated"}:
        _audit(
            "lab.pricing_changed",
            str(branch.id),
            actor,
            remarks=f"{service.code} price updated",
            payload={
                **history,
                "service_code": service.code,
                "changed_by": str(actor.id) if actor else None,
                "changed_at": timezone.now().isoformat(),
            },
            organization_id=str(branch.organization_id),
        )
    return {"status": outcome, "pricing": serialize_pricing_row(service, row, timezone.now().date())}


_HISTORY_FIELDS = (
    "selling_price",
    "cost_price",
    "is_available",
    "report_delivery_hours",
    "home_collection_supported",
    "valid_from",
    "valid_to",
)


def _history_value(row: BranchServicePricing, field: str):
    value = getattr(row, field)
    if value is None:
        return None
    if field in {"selling_price", "cost_price"}:
        return str(value)
    if field in {"valid_from", "valid_to"}:
        return value.isoformat()
    return value


def _history_changes(current: BranchServicePricing, previous: BranchServicePricing | None) -> list[dict]:
    if previous is None:
        return [
            {"field": field, "from": None, "to": _history_value(current, field)}
            for field in _HISTORY_FIELDS
            if _history_value(current, field) is not None
        ]
    changes = []
    for field in _HISTORY_FIELDS:
        before = _history_value(previous, field)
        after = _history_value(current, field)
        if before != after:
            changes.append({"field": field, "from": before, "to": after})
    return changes


def _pricing_audit_events(branch: LabBranch, service_code: str) -> list[dict]:
    if BusinessAudit is None:
        return []
    events = []
    rows = BusinessAudit.objects.filter(event="lab.pricing_changed", resource_id=str(branch.id)).order_by("-created_at")
    for row in rows[:100]:
        details = row.new_value or {}
        payload = details.get("payload") if isinstance(details.get("payload"), dict) else details
        if payload.get("service_code") != service_code:
            continue
        actor = None
        if row.user_id:
            from account.models import User

            actor = _user_name(User.objects.filter(id=row.user_id).first())
        events.append(
            {
                "id": str(row.id),
                "actor": actor,
                "at": row.created_at.isoformat() if row.created_at else None,
                "remarks": row.remarks,
                "changes": payload,
            }
        )
    return events


def pricing_history(branch: LabBranch, service_id) -> list[dict]:
    rows = list(
        BranchServicePricing.objects.filter(branch=branch, service_id=service_id, is_deleted=False)
        .select_related("created_by", "updated_by", "service")
        .order_by("-valid_from", "-created_at")
    )
    payload = []
    for index, row in enumerate(rows):
        previous = rows[index + 1] if index + 1 < len(rows) else None
        payload.append(
            {
                "id": str(row.id),
                "selling_price": str(row.selling_price),
                "cost_price": str(row.cost_price) if row.cost_price is not None else None,
                "is_active": row.is_active,
                "is_available": row.is_available,
                "report_delivery_hours": row.report_delivery_hours,
                "home_collection_supported": row.home_collection_supported,
                "valid_from": row.valid_from.isoformat() if row.valid_from else None,
                "valid_to": row.valid_to.isoformat() if row.valid_to else None,
                "created_by": _user_name(row.created_by),
                "updated_by": _user_name(row.updated_by),
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                "changes": _history_changes(row, previous),
            }
        )
    return payload


def pricing_history_payload(branch: LabBranch, service_id) -> dict:
    rows = pricing_history(branch, service_id)
    service = catalogue_queryset().filter(id=service_id).first()
    return {
        "results": rows,
        "events": _pricing_audit_events(branch, service.code) if service else [],
    }


def download_pricing_template(branch: LabBranch) -> BytesIO:
    workbook = build_lab_pricing_workbook(branch, generated_by="Super Admin")
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer


def _csv_to_pricing_workbook(content: bytes, branch: LabBranch) -> bytes:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV pricing file must be UTF-8.") from exc
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    header_idx = None
    headers: list[str] = []
    for idx, row in enumerate(rows[:20]):
        normalized = [normalize_header(cell) for cell in row]
        if "service_code" in normalized:
            header_idx = idx
            headers = normalized
            break
    if header_idx is None:
        raise ValueError("CSV must include a service_code header row.")
    missing = {"service_code", "selling_price"} - set(headers)
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing))}.")
    branch_col = headers.index("branch_code") if "branch_code" in headers else None

    workbook = Workbook()
    meta = workbook.active
    meta.title = C.METADATA_SHEET_NAME
    meta.append(["Key", "Value"])
    meta.append(["branch_code", branch.branch_code])
    meta.append(["template_version", C.TEMPLATE_VERSION])
    pricing = workbook.create_sheet(C.PRICING_SHEET_NAME)
    pricing.append(list(C.PRICING_HEADERS))
    for row in rows[header_idx + 1 :]:
        if not any(str(cell).strip() for cell in row):
            continue
        values = {headers[i]: row[i] if i < len(row) else "" for i in range(len(headers))}
        if branch_col is not None:
            row_branch = str(values.get("branch_code") or "").strip()
            if row_branch and row_branch != branch.branch_code:
                raise ValueError("CSV branch_code does not match the selected branch.")
        pricing.append([values.get(header, "") for header in C.PRICING_HEADERS])
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _save_upload(uploaded, branch: LabBranch) -> tuple[Path, str]:
    name = (getattr(uploaded, "name", "") or "").lower()
    if not (name.endswith(".xlsx") or name.endswith(".csv")):
        raise ValueError("Upload an .xlsx or .csv pricing file.")
    content = uploaded.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("Pricing workbook exceeds the 12 MB size limit.")
    digest = hashlib.sha256(content).hexdigest()
    workbook_bytes = _csv_to_pricing_workbook(content, branch) if name.endswith(".csv") else content
    tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
    tmp.write(workbook_bytes)
    tmp.close()
    return Path(tmp.name), digest


def _stats_payload(stats) -> dict:
    return {
        "created": stats.created,
        "updated": stats.updated,
        "unchanged": stats.unchanged,
        "skipped": stats.skipped,
        "deactivated": getattr(stats, "deactivated", 0),
        "failed": stats.failed,
        "errors": stats.errors,
    }


def _branch_label(branch_code: str) -> str:
    row = LabBranch.objects.filter(branch_code=branch_code, is_deleted=False).select_related("organization").first()
    if row is None:
        return branch_code
    return f"{row.organization.organization_name} / {row.branch_name} ({branch_code})"


def _run_pricing_import(path: Path, branch: LabBranch, *, dry_run: bool, strict: bool):
    try:
        return import_lab_pricing(path, branch_code=branch.branch_code, dry_run=dry_run, strict=strict)
    except ValueError as exc:
        message = str(exc)
        if message.startswith("branch_code mismatch:"):
            file_code = ""
            if "metadata=" in message:
                file_code = message.split("metadata=", 1)[1].split(",", 1)[0].strip("'\"")
            raise ValueError(
                "This pricing file belongs to "
                f"{_branch_label(file_code) if file_code else 'another branch'}. "
                f"You are importing into {_branch_label(branch.branch_code)}. "
                "Open that branch, or download the template for the selected branch and upload that file."
            ) from exc
        raise


def preview_pricing_import(branch: LabBranch, uploaded) -> dict:
    path, digest = _save_upload(uploaded, branch)
    try:
        stats = _run_pricing_import(path, branch, dry_run=True, strict=False)
    finally:
        path.unlink(missing_ok=True)
    payload = _stats_payload(stats)
    payload["branch_code"] = branch.branch_code
    payload["file_hash"] = digest
    payload["ok"] = stats.failed == 0
    return payload


def confirm_pricing_import(branch: LabBranch, actor, uploaded, preview_ok: bool, file_hash: str | None) -> dict:
    if not preview_ok:
        raise ValueError("Confirm import only after a successful preview.")
    path, digest = _save_upload(uploaded, branch)
    try:
        if file_hash and file_hash != digest:
            raise ValueError("Uploaded workbook does not match the previewed file.")
        if BusinessAudit is not None:
            duplicate = BusinessAudit.objects.filter(
                event="lab.pricing_imported",
                resource_id=str(branch.id),
                remarks=digest,
            ).exists()
            if duplicate:
                raise ValueError("This workbook was already imported for the selected branch.")
        stats = _run_pricing_import(path, branch, dry_run=False, strict=True)
    finally:
        path.unlink(missing_ok=True)
    payload = _stats_payload(stats)
    _audit(
        "lab.pricing_imported",
        str(branch.id),
        actor,
        remarks=digest,
        payload=payload,
        organization_id=str(branch.organization_id),
    )
    payload["ok"] = stats.failed == 0
    return payload


def check_readiness(branch: LabBranch, actor, payload: dict) -> dict:
    pincode = (payload.get("pincode") or "").strip()
    tests = payload.get("tests") or payload.get("test_codes") or []
    if isinstance(tests, str):
        tests = [item.strip() for item in tests.split(",") if item.strip()]
    home = payload.get("home_collection")
    if isinstance(home, str):
        home = home.strip().lower() in {"1", "true", "yes", "home"}
    if not pincode:
        raise ValueError("Pincode is required.")
    if not tests:
        raise ValueError("At least one test code is required.")
    try:
        report = LabOnboardingValidator(
            lab_id=branch.branch_code,
            pincode=pincode,
            test_tokens=list(tests),
            home_collection=bool(home),
            city=(payload.get("city") or None),
        ).run()
    except Exception as exc:
        result = {
            "ready": False,
            "complete": False,
            "error": str(exc),
            "failure_codes": ["VALIDATION_INCOMPLETE"],
            "checks": {},
            "sections": {},
        }
        _audit(
            "lab.readiness_checked",
            str(branch.id),
            actor,
            remarks="incomplete",
            state_after="not_ready",
            payload=result,
            organization_id=str(branch.organization_id),
        )
        return result

    sections = {
        key: {"passed": section.passed, "lines": section.lines, "failure_codes": section.failure_codes}
        for key, section in report.sections.items()
    }
    required = set(report.checks)
    complete = bool(required) and all(key in report.checks for key in required)
    ready = bool(report.ready) and complete and all(report.checks.values())
    result = {
        "ready": ready,
        "complete": complete,
        "failure_codes": report.failure_codes,
        "checks": report.checks,
        "sections": sections,
        "marketplace_ok": report.marketplace_ok,
        "mode": report.mode,
    }
    if not complete:
        result["ready"] = False
    _audit(
        "lab.readiness_checked",
        str(branch.id),
        actor,
        remarks="ready" if result["ready"] else "not_ready",
        state_after="ready" if result["ready"] else "not_ready",
        payload=result,
        organization_id=str(branch.organization_id),
    )
    return result
