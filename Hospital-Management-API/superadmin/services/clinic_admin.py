"""Super Admin clinic list, approval, and access management."""

from __future__ import annotations

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from clinic.models import Clinic, ClinicAdminProfile

try:
    from business_audit.services.business_audit_service import BusinessAuditService
except Exception:  # pragma: no cover
    BusinessAuditService = None


VIEW_FILTERS = {
    "all": Q(),
    "pending": Q(status="pending"),
    "approved": Q(status="approved"),
    "rejected": Q(status="rejected"),
    "inactive": Q(access_status="inactive"),
    "active": Q(access_status="active"),
}


def _audit(action: str, clinic_obj, actor, remarks: str = "", state_before: str = "", state_after: str = "") -> None:
    if BusinessAuditService is None:
        return
    try:
        BusinessAuditService.record(
            action="workflow.completed",
            event=action,
            workflow_type="Marketplace",
            workflow_instance_id=str(clinic_obj.id),
            category="Marketplace",
            domain="superadmin",
            service="clinic_admin",
            operation=action,
            resource_type="Workflow",
            resource_id=str(clinic_obj.id),
            organization_id=str(clinic_obj.id),
            status="Completed",
            outcome="Success",
            actor_type="Admin",
            user_id=str(actor.id) if actor else None,
            remarks=remarks,
            state_before=state_before or None,
            state_after=state_after or None,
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


def clinic_queryset(params) -> Clinic:
    view = _param(params, "view") or "all"
    qs = Clinic.objects.select_related(
        "address",
        "clinicprofile",
        "admin_profile",
        "admin_profile__user",
        "reviewed_by",
        "access_changed_by",
    )
    qs = qs.filter(VIEW_FILTERS.get(view, Q()))
    search = _param(params, "search")
    if search:
        qs = qs.filter(
            Q(name__icontains=search)
            | Q(code__icontains=search)
            | Q(address__city__icontains=search)
            | Q(address__pincode__icontains=search)
        )
    city = _param(params, "city")
    if city:
        qs = qs.filter(address__city__iexact=city)
    pincode = _param(params, "pincode")
    if pincode:
        qs = qs.filter(address__pincode=pincode)
    status = _param(params, "status")
    if status:
        qs = qs.filter(status=status)
    access_status = _param(params, "access_status")
    if access_status:
        qs = qs.filter(access_status=access_status)
    ordering = _param(params, "ordering") or "-created_at"
    if ordering.lstrip("-") not in {"created_at", "name", "status", "access_status"}:
        ordering = "-created_at"
    return qs.order_by(ordering)


def _admin_payload(clinic_obj) -> dict | None:
    profile = _related(clinic_obj, "admin_profile")
    if profile is None:
        return None
    user = profile.user
    return {
        "id": str(profile.id),
        "name": f"{user.first_name} {user.last_name}".strip(),
        "mobile": user.username,
        "email": user.email,
        "kya_completed": profile.kya_completed,
        "kya_verified": profile.kya_verified,
        "approval_date": profile.approval_date.isoformat() if profile.approval_date else None,
        "user_is_active": user.is_active,
    }


def serialize_list_row(row) -> dict:
    address = _related(row, "address")
    admin = _admin_payload(row)
    return {
        "id": str(row.id),
        "code": row.code,
        "name": row.name,
        "city": getattr(address, "city", None),
        "pincode": getattr(address, "pincode", None),
        "primary_contact": row.contact_number_primary,
        "email": row.email_address,
        "status": row.status,
        "is_approved": row.is_approved,
        "access_status": row.access_status,
        "registered_at": row.created_at.isoformat() if row.created_at else None,
        "admin_name": admin["name"] if admin else None,
        "admin_kya_verified": admin["kya_verified"] if admin else False,
        "has_admin": bool(admin),
    }


def live_counts(params=None) -> dict:
    params = params or {}
    base_params = {key: value for key, value in dict(params).items() if key != "view"}

    def count_for(view):
        return clinic_queryset({**base_params, "view": view}).count()

    return {
        "total": count_for("all"),
        "pending": count_for("pending"),
        "approved": count_for("approved"),
        "rejected": count_for("rejected"),
        "active": count_for("active"),
        "inactive": count_for("inactive"),
    }


def serialize_detail(row) -> dict:
    address = _related(row, "address")
    profile = _related(row, "clinicprofile")
    reviewer = row.reviewed_by
    access_actor = row.access_changed_by
    return {
        **serialize_list_row(row),
        "contact_number_secondary": row.contact_number_secondary,
        "website_url": row.website_url,
        "registration_number": row.registration_number,
        "gst_number": row.gst_number,
        "emergency_contact_name": row.emergency_contact_name,
        "emergency_contact_number": row.emergency_contact_number,
        "emergency_email_address": row.emergency_email_address,
        "kyc_completed": row.kyc_completed,
        "kyc_verified": row.kyc_verified,
        "rejection_reason": row.rejection_reason,
        "reviewed_by": (
            f"{reviewer.first_name} {reviewer.last_name}".strip() or reviewer.username
            if reviewer
            else None
        ),
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "access_reason": row.access_reason,
        "access_changed_by": (
            f"{access_actor.first_name} {access_actor.last_name}".strip() or access_actor.username
            if access_actor
            else None
        ),
        "access_changed_at": row.access_changed_at.isoformat() if row.access_changed_at else None,
        "address": (
            {
                "address": address.address,
                "address2": address.address2,
                "city": address.city,
                "state": address.state,
                "pincode": address.pincode,
                "country": address.country,
            }
            if address
            else None
        ),
        "profile": (
            {
                "about": profile.about,
                "established_year": profile.established_year,
                "profile_completion": profile.profile_completion,
                "status": profile.status,
                "kyc_verified": profile.kyc_verified,
            }
            if profile
            else None
        ),
        "admin": _admin_payload(row),
    }


def get_clinic(clinic_id):
    return clinic_queryset({}).filter(id=clinic_id).first()


def _blacklist_refresh_tokens(user) -> None:
    if user is None:
        return
    try:
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
    except Exception:
        return
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


@transaction.atomic
def approve_clinic(row, actor) -> None:
    clinic_obj = Clinic.objects.select_for_update().get(pk=row.pk)
    if clinic_obj.status != "pending":
        raise ValueError("Only a pending clinic can be approved.")
    before = clinic_obj.status
    clinic_obj.status = "approved"
    clinic_obj.is_approved = True
    clinic_obj.kyc_completed = True
    clinic_obj.kyc_verified = True
    clinic_obj.rejection_reason = None
    clinic_obj.reviewed_by = actor
    clinic_obj.reviewed_at = timezone.now()
    clinic_obj.save(
        update_fields=[
            "status",
            "is_approved",
            "kyc_completed",
            "kyc_verified",
            "rejection_reason",
            "reviewed_by",
            "reviewed_at",
            "updated_at",
        ]
    )
    _audit("clinic.approved", clinic_obj, actor, state_before=before, state_after="approved")


@transaction.atomic
def reject_clinic(row, actor, reason: str) -> None:
    if not reason:
        raise ValueError("Rejection reason is required.")
    clinic_obj = Clinic.objects.select_for_update().get(pk=row.pk)
    if clinic_obj.status != "pending":
        raise ValueError("Only a pending clinic can be rejected.")
    before = clinic_obj.status
    clinic_obj.status = "rejected"
    clinic_obj.is_approved = False
    clinic_obj.rejection_reason = reason
    clinic_obj.access_status = "inactive"
    clinic_obj.reviewed_by = actor
    clinic_obj.reviewed_at = timezone.now()
    clinic_obj.save(
        update_fields=[
            "status",
            "is_approved",
            "rejection_reason",
            "access_status",
            "reviewed_by",
            "reviewed_at",
            "updated_at",
        ]
    )
    _audit("clinic.rejected", clinic_obj, actor, reason, state_before=before, state_after="rejected")


@transaction.atomic
def activate_clinic(row, actor) -> None:
    clinic_obj = Clinic.objects.select_for_update().get(pk=row.pk)
    if clinic_obj.status != "approved" or not clinic_obj.is_approved:
        raise ValueError("Only an approved clinic can be activated.")
    if clinic_obj.access_status == "active":
        raise ValueError("Clinic access is already active.")
    before = clinic_obj.access_status
    clinic_obj.access_status = "active"
    clinic_obj.access_reason = None
    clinic_obj.access_changed_by = actor
    clinic_obj.access_changed_at = timezone.now()
    clinic_obj.save(
        update_fields=[
            "access_status",
            "access_reason",
            "access_changed_by",
            "access_changed_at",
            "updated_at",
        ]
    )
    profile = ClinicAdminProfile.objects.filter(clinic=clinic_obj).select_related("user").first()
    if profile and profile.kya_verified:
        profile.user.is_active = True
        profile.user.save(update_fields=["is_active"])
    _audit("clinic.activated", clinic_obj, actor, state_before=before, state_after="active")


@transaction.atomic
def deactivate_clinic(row, actor, reason: str) -> None:
    if not reason:
        raise ValueError("Deactivation reason is required.")
    clinic_obj = Clinic.objects.select_for_update().get(pk=row.pk)
    if clinic_obj.status != "approved" or not clinic_obj.is_approved:
        raise ValueError("Only an approved clinic can be deactivated.")
    if clinic_obj.access_status != "active":
        raise ValueError("Clinic access is already inactive.")
    before = clinic_obj.access_status
    clinic_obj.access_status = "inactive"
    clinic_obj.access_reason = reason
    clinic_obj.access_changed_by = actor
    clinic_obj.access_changed_at = timezone.now()
    clinic_obj.save(
        update_fields=[
            "access_status",
            "access_reason",
            "access_changed_by",
            "access_changed_at",
            "updated_at",
        ]
    )
    profile = ClinicAdminProfile.objects.filter(clinic=clinic_obj).select_related("user").first()
    if profile:
        profile.user.is_active = False
        profile.user.save(update_fields=["is_active"])
        _blacklist_refresh_tokens(profile.user)
    _audit("clinic.deactivated", clinic_obj, actor, reason, state_before=before, state_after="inactive")
