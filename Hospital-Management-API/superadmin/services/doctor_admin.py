"""Super Admin doctor list, review, approval, and document access."""

from __future__ import annotations

from django.db.models import Q
from django.http import FileResponse, Http404
from django.utils import timezone

from account.models import User
from doctor.models import (
    DoctorDocumentAccessLog,
    DoctorDocumentVersion,
    DoctorMembership,
    DoctorReviewEvent,
    DoctorReviewNote,
    Education,
    KYCStatus,
    doctor,
)
from doctor.services.onboarding_service import current_documents, mask_aadhaar, mask_pan

try:
    from business_audit.services.business_audit_service import BusinessAuditService
except Exception:  # pragma: no cover
    BusinessAuditService = None


VIEW_FILTERS = {
    "all": Q(),
    "onboarding": Q(application_status__in=["submitted", "resubmitted", "correction_requested", "draft"]),
    "kyc": Q(kyc_overall_status__in=["pending_review", "incomplete", "failed"]),
    "pending": Q(application_status__in=["submitted", "resubmitted", "correction_requested"]),
    "approved": Q(application_status="approved", account_access_status="active"),
    "rejected": Q(application_status="rejected"),
    "suspended": Q(account_access_status__in=["suspended", "deactivated"]),
}


def _audit(action: str, doctor_obj, actor, remarks: str = "") -> None:
    if BusinessAuditService is None:
        return
    try:
        BusinessAuditService.record(
            action=action,
            event=action,
            workflow_type="doctor_onboarding",
            workflow_instance_id=str(doctor_obj.id),
            category="administration",
            domain="superadmin",
            service="doctor_admin",
            operation=action,
            resource_type="doctor",
            resource_id=str(doctor_obj.id),
            organization_id="platform",
            status="completed",
            actor_type="user",
            user_id=str(actor.id) if actor else None,
            remarks=remarks,
            validate_references=False,
        )
    except Exception:
        pass


def _param(params, key: str) -> str:
    value = params.get(key) if params is not None else None
    if isinstance(value, (list, tuple)):
        value = value[-1] if value else ""
    return str(value or "").strip()


def doctor_queryset(params) -> doctor:
    view = _param(params, "view") or "all"
    qs = doctor.objects.select_related(
        "user", "address", "registration", "government_ids", "kyc_status", "assigned_reviewer"
    ).prefetch_related("document_versions", "education", "memberships")
    qs = qs.filter(VIEW_FILTERS.get(view, Q()))
    search = _param(params, "search")
    if search:
        qs = qs.filter(
            Q(user__first_name__icontains=search)
            | Q(user__last_name__icontains=search)
            | Q(user__username__icontains=search)
            | Q(public_id__icontains=search)
            | Q(registration__medical_registration_number__icontains=search)
        )
    city = _param(params, "city")
    if city:
        qs = qs.filter(address__city__iexact=city)
    pincode = _param(params, "pincode")
    if pincode:
        qs = qs.filter(address__pincode=pincode)
    specialty = _param(params, "specialty")
    if specialty:
        qs = qs.filter(primary_specialization__icontains=specialty)
    application_status = _param(params, "application_status")
    if application_status:
        qs = qs.filter(application_status=application_status)
    return qs.order_by("-created_at")


def _related(row, name):
    try:
        return getattr(row, name)
    except Exception:
        return None


def approval_documents_complete(row) -> bool:
    """Approval needs PAN, Aadhaar, and registration certificate only.

    Education, profile photo, and digital signature are uploaded after login.
    Registration files may exist as current versions or as the legacy file fields.
    """
    docs = current_documents(row)
    gov = _related(row, "government_ids")
    registration = _related(row, "registration")
    has_pan = bool(docs["pan"] or (gov and gov.pan_card_file))
    has_aadhaar = bool(docs["aadhaar"] or (gov and gov.aadhar_card_file))
    has_registration = bool(
        docs["registration"] or (registration and registration.registration_certificate)
    )
    return has_pan and has_aadhaar and has_registration


def serialize_list_row(row) -> dict:
    address = _related(row, "address")
    gov = _related(row, "government_ids")
    registration = _related(row, "registration")
    sla_overdue = bool(row.sla_due_at and row.sla_due_at < timezone.now() and row.application_status in {"submitted", "resubmitted"})
    return {
        "id": str(row.id),
        "application_reference": row.public_id,
        "name": f"{row.user.first_name} {row.user.last_name}".strip(),
        "mobile": row.user.username,
        "email": row.user.email,
        "specialty": row.primary_specialization,
        "city": getattr(address, "city", None),
        "pincode": getattr(address, "pincode", None),
        "application_status": row.application_status,
        "kyc_overall_status": row.kyc_overall_status,
        "account_access_status": row.account_access_status,
        "documents_complete": approval_documents_complete(row),
        "duplicate_warning": row.duplicate_warning,
        "pan_card_number": mask_pan(getattr(gov, "pan_card_number", "")),
        "aadhar_card_number": mask_aadhaar(getattr(gov, "aadhar_card_number", "")),
        "medical_registration_number": getattr(registration, "medical_registration_number", None),
        "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
        "sla_overdue": sla_overdue,
        "assigned_reviewer": (
            f"{row.assigned_reviewer.first_name} {row.assigned_reviewer.last_name}".strip()
            if row.assigned_reviewer
            else None
        ),
        "uploaded_documents": uploaded_documents(row),
    }


def live_counts(params=None) -> dict:
    params = params or {}
    base = doctor_queryset({**params, "view": "all"})
    def count_for(view):
        return doctor_queryset({**params, "view": view}).count()

    by_city = {}
    by_pincode = {}
    by_specialty = {}
    pending_by_city = {}
    specialty_outcomes = {}
    for row in base.select_related("address"):
        address = _related(row, "address")
        city = getattr(address, "city", None) or "Unknown"
        pincode = getattr(address, "pincode", None) or "Unknown"
        specialty = row.primary_specialization or "Unknown"
        by_city[city] = by_city.get(city, 0) + 1
        by_pincode[pincode] = by_pincode.get(pincode, 0) + 1
        by_specialty[specialty] = by_specialty.get(specialty, 0) + 1
        if row.application_status in {"submitted", "resubmitted", "correction_requested"}:
            pending_by_city[city] = pending_by_city.get(city, 0) + 1
        bucket = specialty_outcomes.setdefault(specialty, {"approved": 0, "rejected": 0})
        if row.application_status == "approved":
            bucket["approved"] += 1
        if row.application_status == "rejected":
            bucket["rejected"] += 1
    return {
        "total": count_for("all"),
        "onboarding": count_for("onboarding"),
        "kyc": count_for("kyc"),
        "pending": count_for("pending"),
        "approved": count_for("approved"),
        "rejected": count_for("rejected"),
        "suspended": count_for("suspended"),
        "by_city": by_city,
        "by_pincode": by_pincode,
        "by_specialty": by_specialty,
        "pending_by_city": pending_by_city,
        "outcomes_by_specialty": specialty_outcomes,
    }


def serialize_detail(row) -> dict:
    address = _related(row, "address")
    gov = _related(row, "government_ids")
    registration = _related(row, "registration")
    education = [
        {
            "id": str(item.id),
            "qualification": item.qualification,
            "institute": item.institute,
            "year_of_completion": item.year_of_completion,
            "has_certificate": bool(item.certificate),
        }
        for item in Education.objects.filter(doctor=row)
    ]
    versions = [
        {
            "id": str(item.id),
            "kind": item.kind,
            "version": item.version,
            "status": item.verification_status,
            "is_current": item.is_current,
            "uploaded_at": item.uploaded_at.isoformat() if item.uploaded_at else None,
            "original_name": item.original_name,
            "education_id": str(item.education_id) if item.education_id else None,
            "rejection_reason": item.rejection_reason,
        }
        for item in DoctorDocumentVersion.objects.filter(doctor=row)
    ]
    return {
        **serialize_list_row(row),
        "dob": row.dob.isoformat() if row.dob else None,
        "gender": row.gender,
        "address": getattr(address, "address", None),
        "state": getattr(address, "state", None),
        "medical_council": getattr(registration, "medical_council", None),
        "registration_valid_upto": (
            registration.valid_upto.isoformat() if registration and registration.valid_upto else None
        ),
        "pan_card_number_full": getattr(gov, "pan_card_number", None),
        "aadhar_card_number_full": getattr(gov, "aadhar_card_number", None),
        "education": education,
        "documents": current_documents(row),
        "legacy_documents": legacy_documents(row),
        "uploaded_documents": uploaded_documents(row),
        "document_checklist": document_checklist(row),
        "document_versions": versions,
        "duplicate_details": row.duplicate_details,
        "correction_note": row.correction_note,
        "rejection_reason": row.rejection_reason,
        "notes": [
            {
                "id": str(note.id),
                "note": note.note,
                "author": note.author.username if note.author else None,
                "created_at": note.created_at.isoformat(),
            }
            for note in row.review_notes.all()
        ],
        "timeline": [
            {
                "id": str(event.id),
                "action": event.action,
                "details": event.details,
                "actor": event.actor.username if event.actor else None,
                "created_at": event.created_at.isoformat(),
            }
            for event in row.review_events.all()
        ],
        "completeness": {
            "documents_complete": approval_documents_complete(row),
            "has_address": bool(address and address.city and address.pincode and address.pincode != "NA"),
            "has_specialty": bool(row.primary_specialization and row.primary_specialization != "General"),
            "education_count": len(education),
        },
    }


KIND_LABELS = {
    "pan": "PAN card",
    "aadhaar": "Aadhaar card",
    "registration": "Medical registration certificate",
    "education": "Education certificate",
    "photo": "Profile photo",
    "signature": "Digital signature",
    "membership": "Membership certificate",
}


def _file_name(file_field, fallback: str) -> str:
    name = getattr(file_field, "name", "") or ""
    return name.rsplit("/", 1)[-1] if name else fallback


def _stored_name(file_field) -> str:
    return getattr(file_field, "name", "") or ""


def _related_rows(row, name, queryset):
    cache = getattr(row, "_prefetched_objects_cache", {})
    if name in cache:
        return list(getattr(row, name).all())
    return list(queryset)


def _uploaded_item(
    *,
    item_id: str,
    source: str,
    kind: str,
    label: str,
    original_name: str,
    status: str = "uploaded",
    document_id=None,
    education_id=None,
    membership_id=None,
    is_current: bool = True,
    can_review: bool = False,
    version=None,
) -> dict:
    return {
        "id": item_id,
        "source": source,
        "kind": kind,
        "label": label,
        "status": status,
        "uploaded": True,
        "original_name": original_name,
        "document_id": document_id,
        "education_id": education_id,
        "membership_id": membership_id,
        "is_current": is_current,
        "can_review": can_review,
        "version": version,
    }


def uploaded_documents(row) -> list[dict]:
    items = []
    version_paths = set()
    versions = _related_rows(
        row,
        "document_versions",
        DoctorDocumentVersion.objects.filter(doctor=row).order_by("kind", "-version"),
    )
    versions = sorted(versions, key=lambda item: (item.kind, -item.version))
    for item in versions:
        if not item.file:
            continue
        version_paths.add(_stored_name(item.file))
        label = KIND_LABELS.get(item.kind, item.kind)
        if item.kind == "education" and item.education_id:
            education = next((edu for edu in _related_rows(row, "education", Education.objects.filter(doctor=row)) if edu.id == item.education_id), None)
            if education:
                label = f"Education certificate: {education.qualification}"
        if not item.is_current:
            label = f"{label} v{item.version}"
        items.append(
            _uploaded_item(
                item_id=str(item.id),
                source="version",
                kind=item.kind,
                label=label,
                original_name=item.original_name or _file_name(item.file, item.kind),
                status=item.verification_status,
                document_id=str(item.id),
                education_id=str(item.education_id) if item.education_id else None,
                is_current=item.is_current,
                can_review=item.is_current,
                version=item.version,
            )
        )

    gov = _related(row, "government_ids")
    registration = _related(row, "registration")
    kyc = _related(row, "kyc_status")

    def add_legacy(kind, file_field, label, education_id=None, membership_id=None):
        if not file_field:
            return
        stored = _stored_name(file_field)
        if stored and stored in version_paths:
            return
        suffix = membership_id or education_id or kind
        items.append(
            _uploaded_item(
                item_id=f"legacy-{kind}-{suffix}",
                source="legacy",
                kind=kind,
                label=label,
                original_name=_file_name(file_field, kind),
                education_id=education_id,
                membership_id=membership_id,
            )
        )

    add_legacy("pan", getattr(gov, "pan_card_file", None) if gov else None, KIND_LABELS["pan"])
    add_legacy("aadhaar", getattr(gov, "aadhar_card_file", None) if gov else None, KIND_LABELS["aadhaar"])
    add_legacy(
        "registration",
        getattr(registration, "registration_certificate", None) if registration else None,
        KIND_LABELS["registration"],
    )
    for education in _related_rows(row, "education", Education.objects.filter(doctor=row)):
        add_legacy(
            "education",
            education.certificate,
            f"Education certificate: {education.qualification}",
            education_id=str(education.id),
        )
    add_legacy("photo", row.photo, KIND_LABELS["photo"])
    add_legacy("signature", getattr(kyc, "digital_signature", None) if kyc else None, KIND_LABELS["signature"])
    for membership in _related_rows(row, "memberships", DoctorMembership.objects.filter(doctor=row)):
        add_legacy(
            "membership",
            membership.certificate,
            f"Membership certificate: {membership.organization_name}",
            membership_id=str(membership.id),
        )
    return items


def document_checklist(row) -> list[dict]:
    uploaded = uploaded_documents(row)
    current_files = [item for item in uploaded if item.get("is_current", True)]
    slots = []

    def add_slot(kind, label, education_id=None, membership_id=None):
        files = [
            item
            for item in current_files
            if item["kind"] == kind
            and item.get("education_id") == education_id
            and item.get("membership_id") == membership_id
        ]
        slots.append(
            {
                "kind": kind,
                "label": label,
                "uploaded": bool(files),
                "education_id": education_id,
                "membership_id": membership_id,
                "files": files,
            }
        )

    add_slot("pan", KIND_LABELS["pan"])
    add_slot("aadhaar", KIND_LABELS["aadhaar"])
    add_slot("registration", KIND_LABELS["registration"])
    education_rows = _related_rows(row, "education", Education.objects.filter(doctor=row))
    if education_rows:
        for education in education_rows:
            add_slot(
                "education",
                f"Education certificate: {education.qualification}",
                education_id=str(education.id),
            )
    else:
        add_slot("education", KIND_LABELS["education"])
    add_slot("photo", KIND_LABELS["photo"])
    add_slot("signature", KIND_LABELS["signature"])
    for membership in _related_rows(row, "memberships", DoctorMembership.objects.filter(doctor=row)):
        if membership.certificate:
            add_slot(
                "membership",
                f"Membership certificate: {membership.organization_name}",
                membership_id=str(membership.id),
            )
    previous = [item for item in uploaded if item.get("is_current") is False]
    for item in previous:
        slots.append(
            {
                "kind": item["kind"],
                "label": item["label"],
                "uploaded": True,
                "education_id": item.get("education_id"),
                "membership_id": item.get("membership_id"),
                "files": [item],
            }
        )
    return slots


def legacy_documents(row) -> list[dict]:
    items = []
    gov = _related(row, "government_ids")
    registration = _related(row, "registration")
    kyc = _related(row, "kyc_status")
    if gov and gov.pan_card_file:
        items.append({"kind": "pan", "label": "PAN card", "original_name": _file_name(gov.pan_card_file, "pan")})
    if gov and gov.aadhar_card_file:
        items.append({"kind": "aadhaar", "label": "Aadhaar card", "original_name": _file_name(gov.aadhar_card_file, "aadhaar")})
    if registration and registration.registration_certificate:
        items.append(
            {
                "kind": "registration",
                "label": "Medical registration certificate",
                "original_name": _file_name(registration.registration_certificate, "registration"),
            }
        )
    for education in Education.objects.filter(doctor=row):
        if education.certificate:
            items.append(
                {
                    "kind": "education",
                    "label": f"Education certificate: {education.qualification}",
                    "education_id": str(education.id),
                    "original_name": _file_name(education.certificate, "education"),
                }
            )
    if row.photo:
        items.append({"kind": "photo", "label": "Profile photo", "original_name": _file_name(row.photo, "photo")})
    if kyc and kyc.digital_signature:
        items.append(
            {
                "kind": "signature",
                "label": "Digital signature",
                "original_name": _file_name(kyc.digital_signature, "signature"),
            }
        )
    return items


def _legacy_file(row, kind: str, education_id=None):
    if kind == "pan":
        gov = _related(row, "government_ids")
        return getattr(gov, "pan_card_file", None)
    if kind == "aadhaar":
        gov = _related(row, "government_ids")
        return getattr(gov, "aadhar_card_file", None)
    if kind == "registration":
        registration = _related(row, "registration")
        return getattr(registration, "registration_certificate", None)
    if kind == "education":
        education = Education.objects.filter(doctor=row, id=education_id).first()
        return getattr(education, "certificate", None) if education else None
    if kind == "photo":
        return row.photo
    if kind == "signature":
        kyc = _related(row, "kyc_status")
        return getattr(kyc, "digital_signature", None)
    if kind == "membership":
        membership = DoctorMembership.objects.filter(doctor=row, id=education_id).first()
        return getattr(membership, "certificate", None) if membership else None
    return None


def stream_document(row, document_id, actor, action="preview"):
    document = DoctorDocumentVersion.objects.filter(doctor=row, id=document_id).first()
    if document is None or not document.file:
        raise Http404("Document not found.")
    DoctorDocumentAccessLog.objects.create(
        doctor=row,
        document=document,
        actor=actor,
        action=action,
        kind=document.kind,
    )
    return FileResponse(document.file.open("rb"), as_attachment=(action == "download"), filename=document.original_name or document.kind)


def stream_membership_document(row, membership_id, actor, action="preview"):
    membership = DoctorMembership.objects.filter(doctor=row, id=membership_id).first()
    file_field = getattr(membership, "certificate", None) if membership else None
    if not file_field:
        raise Http404("Document not found.")
    DoctorDocumentAccessLog.objects.create(
        doctor=row,
        document=None,
        actor=actor,
        action=action,
        kind="membership",
    )
    return FileResponse(
        file_field.open("rb"),
        as_attachment=(action == "download"),
        filename=_file_name(file_field, "membership"),
    )


def stream_legacy_document(row, kind: str, actor, action="preview", education_id=None):
    file_field = _legacy_file(row, kind, education_id=education_id)
    if not file_field:
        raise Http404("Document not found.")
    DoctorDocumentAccessLog.objects.create(
        doctor=row,
        document=None,
        actor=actor,
        action=action,
        kind=kind,
    )
    return FileResponse(
        file_field.open("rb"),
        as_attachment=(action == "download"),
        filename=_file_name(file_field, kind),
    )


def add_note(row, actor, note: str) -> DoctorReviewNote:
    item = DoctorReviewNote.objects.create(doctor=row, author=actor, note=note)
    DoctorReviewEvent.objects.create(doctor=row, actor=actor, action="note_added")
    return item


def assign_reviewer(row, actor, reviewer_id) -> None:
    reviewer = User.objects.filter(id=reviewer_id, is_staff=True).first()
    if reviewer is None:
        raise ValueError("Reviewer not found.")
    row.assigned_reviewer = reviewer
    row.save(update_fields=["assigned_reviewer"])
    DoctorReviewEvent.objects.create(
        doctor=row, actor=actor, action="reviewer_assigned", details={"reviewer_id": str(reviewer.id)}
    )


def review_document(row, actor, document_id, status_value: str, reason: str = "") -> None:
    document = DoctorDocumentVersion.objects.filter(doctor=row, id=document_id, is_current=True).first()
    if document is None:
        raise ValueError("Document not found.")
    if status_value not in {"verified", "rejected", "reupload_required", "under_review"}:
        raise ValueError("Invalid document status.")
    if status_value in {"rejected", "reupload_required"} and not reason:
        raise ValueError("A document rejection reason is required.")
    document.verification_status = status_value
    document.rejection_reason = reason or None
    document.save(update_fields=["verification_status", "rejection_reason"])
    DoctorReviewEvent.objects.create(
        doctor=row,
        actor=actor,
        action="document_reviewed",
        details={"document_id": str(document.id), "status": status_value},
    )


def request_correction(row, actor, note: str) -> None:
    if not note:
        raise ValueError("Correction note is required.")
    row.application_status = "correction_requested"
    row.correction_note = note
    row.kyc_overall_status = "failed"
    row.account_access_status = "blocked"
    row.user.is_active = False
    row.user.save(update_fields=["is_active"])
    row.save()
    DoctorReviewEvent.objects.create(doctor=row, actor=actor, action="correction_requested", details={"note": note})
    _audit("doctor.correction_requested", row, actor, note)


def approve_doctor(row, actor) -> None:
    if row.application_status == "approved" and row.account_access_status == "active":
        raise ValueError("Already approved.")
    current_docs = DoctorDocumentVersion.objects.filter(doctor=row, is_current=True)
    if not approval_documents_complete(row):
        raise ValueError("Mandatory documents are incomplete.")
    if current_docs.exclude(verification_status="verified").exists():
        raise ValueError("Verify every current document before approval.")
    row.application_status = "approved"
    row.kyc_overall_status = "verified"
    row.account_access_status = "active"
    row.status = "approved"
    row.is_approved = True
    row.kyc_verified = True
    row.rejection_reason = None
    row.user.is_active = True
    row.user.status = True
    row.user.save(update_fields=["is_active", "status"])
    row.save()
    kyc, _ = KYCStatus.objects.get_or_create(doctor=row)
    kyc.kya_verified = True
    kyc.reviewed_by = actor
    kyc.verified_at = timezone.now()
    kyc.registration_status = "approved"
    kyc.pan_status = "approved"
    kyc.aadhar_status = "approved"
    kyc.save()
    DoctorReviewEvent.objects.create(doctor=row, actor=actor, action="approved")
    _audit("doctor.approved", row, actor)


def reject_doctor(row, actor, reason: str) -> None:
    if not reason:
        raise ValueError("Rejection reason is required.")
    row.application_status = "rejected"
    row.kyc_overall_status = "failed"
    row.account_access_status = "blocked"
    row.status = "rejected"
    row.is_approved = False
    row.rejection_reason = reason
    row.user.is_active = False
    row.user.status = False
    row.user.save(update_fields=["is_active", "status"])
    row.save()
    DoctorReviewEvent.objects.create(doctor=row, actor=actor, action="rejected", details={"reason": reason})
    _audit("doctor.rejected", row, actor, reason)


def _blacklist_refresh_tokens(user) -> None:
    try:
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
    except Exception:
        return
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)


def deactivate_doctor(row, actor) -> None:
    if row.application_status != "approved":
        raise ValueError("Only an approved doctor can be removed from the platform. Delete the registration request instead.")
    if row.account_access_status == "deactivated":
        raise ValueError("This doctor is already removed from the platform.")
    row.account_access_status = "deactivated"
    row.user.is_active = False
    row.user.save(update_fields=["is_active"])
    row.save(update_fields=["account_access_status"])
    _blacklist_refresh_tokens(row.user)
    DoctorReviewEvent.objects.create(doctor=row, actor=actor, action="deactivated")
    _audit("doctor.deactivated", row, actor)


def delete_application(row, actor) -> None:
    if row.application_status == "approved":
        raise ValueError("Approved doctors cannot be deleted. Remove the doctor from the platform instead.")
    DoctorReviewEvent.objects.create(doctor=row, actor=actor, action="application_deleted")
    _audit("doctor.application_deleted", row, actor)
    user = row.user
    row.delete()
    if user and not doctor.objects.filter(user=user).exists():
        user.delete()
