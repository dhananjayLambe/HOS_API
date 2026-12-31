"""Doctor onboarding: OTP, draft resume, mandatory documents, and submit."""

from __future__ import annotations

import hashlib
import re
from datetime import timedelta

from django.contrib.auth.models import Group
from django.core import signing
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from account.models import User
from clinic.models import Clinic
from doctor.consent import record_phase1_consents
from doctor.models import (
    SPECIALIZATION_CHOICES,
    DoctorAddress,
    DoctorDocumentVersion,
    DoctorDuplicateAlert,
    DoctorReviewEvent,
    Education,
    GovernmentID,
    Registration,
    Specialization,
    doctor,
)

RESUME_SALT = "doctor-onboarding-resume"
RESUME_MAX_AGE = 60 * 60 * 24
OTP_TTL = 300
PINCODE_RE = re.compile(r"^[1-9][0-9]{5}$")
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
AADHAAR_RE = re.compile(r"^[0-9]{12}$")
ALLOWED_DOC_EXT = {"pdf", "jpg", "jpeg", "png"}
MAX_ID_BYTES = 2 * 1024 * 1024
MAX_CERT_BYTES = 5 * 1024 * 1024
SLA_HOURS = 48


def specialty_master() -> list[dict]:
    return [{"code": code, "label": label} for code, label in SPECIALIZATION_CHOICES]


def _otp_key(phone: str) -> str:
    return f"doctor_onboarding_otp:{phone}"


def send_onboarding_otp(phone: str) -> str:
    from account.api.views import _generate_otp, _log_dev_otp

    otp = _generate_otp()
    cache.set(_otp_key(phone), otp, OTP_TTL)
    _log_dev_otp(action="onboarding_send", phone=phone, role="doctor", otp=otp)
    return otp


def verify_onboarding_otp(phone: str, otp: str) -> str:
    cached = cache.get(_otp_key(phone))
    if not cached or str(cached) != str(otp):
        raise ValueError("OTP mismatched or expired.")
    cache.delete(_otp_key(phone))
    return signing.dumps({"phone": phone}, salt=RESUME_SALT)


def phone_from_resume_token(token: str) -> str:
    payload = signing.loads(token, salt=RESUME_SALT, max_age=RESUME_MAX_AGE)
    return str(payload["phone"])


def mask_pan(value: str | None) -> str:
    raw = (value or "").strip()
    if len(raw) < 4:
        return "****"
    return f"{raw[:2]}******{raw[-2:]}"


def mask_aadhaar(value: str | None) -> str:
    raw = (value or "").strip()
    if len(raw) < 4:
        return "****"
    return f"********{raw[-4:]}"


def _file_ext(uploaded) -> str:
    name = getattr(uploaded, "name", "") or ""
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def validate_upload(uploaded, *, max_bytes: int) -> None:
    if uploaded is None:
        raise ValueError("File is required.")
    if _file_ext(uploaded) not in ALLOWED_DOC_EXT:
        raise ValueError("Only PDF, JPG, JPEG, and PNG files are allowed.")
    size = getattr(uploaded, "size", 0) or 0
    if size <= 0:
        raise ValueError("Uploaded file is empty or unreadable.")
    if size > max_bytes:
        raise ValueError("Uploaded file exceeds the allowed size.")
    header = uploaded.read(8)
    uploaded.seek(0)
    if not header:
        raise ValueError("Uploaded file is unreadable.")


def _sha256(uploaded) -> str:
    digest = hashlib.sha256()
    for chunk in uploaded.chunks():
        digest.update(chunk)
    uploaded.seek(0)
    return digest.hexdigest()


def find_duplicates(*, mobile: str, pan: str, aadhaar: str, registration_number: str, exclude_doctor_id=None):
    matches = []
    qs_user = User.objects.filter(username=mobile)
    if qs_user.exists():
        existing = doctor.objects.filter(user__username=mobile).first()
        if existing and existing.id != exclude_doctor_id:
            matches.append({"field": "mobile", "doctor_id": str(existing.id), "public_id": existing.public_id})
    if pan:
        gov = GovernmentID.objects.filter(pan_card_number=pan).select_related("doctor").first()
        if gov and gov.doctor_id != exclude_doctor_id:
            matches.append({"field": "pan", "doctor_id": str(gov.doctor_id), "public_id": gov.doctor.public_id})
    if aadhaar:
        gov = GovernmentID.objects.filter(aadhar_card_number=aadhaar).select_related("doctor").first()
        if gov and gov.doctor_id != exclude_doctor_id:
            matches.append({"field": "aadhaar", "doctor_id": str(gov.doctor_id), "public_id": gov.doctor.public_id})
    if registration_number:
        reg = Registration.objects.filter(medical_registration_number=registration_number).select_related("doctor").first()
        if reg and reg.doctor_id != exclude_doctor_id:
            matches.append(
                {
                    "field": "medical_registration_number",
                    "doctor_id": str(reg.doctor_id),
                    "public_id": reg.doctor.public_id,
                }
            )
    return matches


def _record_event(doctor_obj, action: str, actor=None, details=None) -> None:
    DoctorReviewEvent.objects.create(
        doctor=doctor_obj,
        actor=actor,
        action=action,
        details=details or {},
    )


def _store_version(doctor_obj, kind: str, uploaded, education=None) -> DoctorDocumentVersion:
    current = DoctorDocumentVersion.objects.filter(
        doctor=doctor_obj, kind=kind, education=education, is_current=True
    )
    next_version = (current.order_by("-version").values_list("version", flat=True).first() or 0) + 1
    current.update(is_current=False)
    version = DoctorDocumentVersion(
        doctor=doctor_obj,
        education=education,
        kind=kind,
        version=next_version,
        original_name=getattr(uploaded, "name", "") or "",
        content_type=getattr(uploaded, "content_type", "") or "",
        size_bytes=getattr(uploaded, "size", 0) or 0,
        sha256=_sha256(uploaded),
        verification_status="uploaded",
        is_current=True,
    )
    version.file.save(uploaded.name, uploaded, save=True)
    if kind == "pan":
        GovernmentID.objects.filter(doctor=doctor_obj).update(pan_card_file=version.file.name)
    elif kind == "aadhaar":
        GovernmentID.objects.filter(doctor=doctor_obj).update(aadhar_card_file=version.file.name)
    elif kind == "registration":
        Registration.objects.filter(doctor=doctor_obj).update(registration_certificate=version.file.name)
    elif kind == "education" and education is not None:
        education.certificate = version.file.name
        education.save(update_fields=["certificate"])
    return version


def current_documents(doctor_obj) -> dict:
    docs = {
        "pan": None,
        "aadhaar": None,
        "registration": None,
        "education": [],
    }
    for row in DoctorDocumentVersion.objects.filter(doctor=doctor_obj, is_current=True):
        payload = {
            "id": str(row.id),
            "kind": row.kind,
            "version": row.version,
            "status": row.verification_status,
            "uploaded_at": row.uploaded_at.isoformat() if row.uploaded_at else None,
            "original_name": row.original_name,
            "education_id": str(row.education_id) if row.education_id else None,
            "rejection_reason": row.rejection_reason,
        }
        if row.kind == "education":
            docs["education"].append(payload)
        else:
            docs[row.kind] = payload
    return docs


def documents_complete(doctor_obj) -> bool:
    docs = current_documents(doctor_obj)
    education_rows = list(Education.objects.filter(doctor=doctor_obj))
    if not docs["pan"] or not docs["aadhaar"] or not docs["registration"]:
        return False
    if not education_rows:
        return False
    uploaded_edu = {item["education_id"] for item in docs["education"]}
    return all(str(row.id) in uploaded_edu and bool(row.certificate) for row in education_rows)


@transaction.atomic
def save_draft(*, phone: str, data: dict, files: dict) -> doctor:
    user = User.objects.filter(username=phone).first()
    doctor_obj = doctor.objects.filter(user=user).first() if user else None
    if doctor_obj and doctor_obj.application_status not in {"draft", "correction_requested"}:
        raise ValueError("An application already exists for this mobile number.")
    if user and doctor_obj is None and user.groups.exclude(name="doctor").exists():
        raise ValueError("This mobile number is already registered.")

    pan = (data.get("pan_card_number") or "").strip().upper()
    aadhaar = (data.get("aadhar_card_number") or "").strip()
    registration_number = (data.get("medical_registration_number") or "").strip()
    matches = find_duplicates(
        mobile=phone,
        pan=pan,
        aadhaar=aadhaar,
        registration_number=registration_number,
        exclude_doctor_id=getattr(doctor_obj, "id", None),
    )
    blocking = [item for item in matches if item["field"] == "mobile"]
    if blocking:
        raise ValueError("This mobile number already has a doctor application.")
    identity_matches = [item for item in matches if item["field"] != "mobile"]
    if identity_matches:
        DoctorDuplicateAlert.objects.create(
            existing_doctor_id=identity_matches[0]["doctor_id"],
            attempted_mobile=phone,
            match_fields=[item["field"] for item in identity_matches],
            details={"matches": identity_matches},
        )

    if user is None:
        user = User.objects.create(
            username=phone,
            first_name=data.get("first_name") or "Doctor",
            last_name=data.get("last_name") or "",
            email=data.get("email") or "",
            status=False,
            is_active=False,
        )
        group, _ = Group.objects.get_or_create(name="doctor")
        user.groups.add(group)
    else:
        user.first_name = data.get("first_name") or user.first_name
        user.last_name = data.get("last_name") or user.last_name
        user.email = data.get("email") or user.email
        user.is_active = False
        user.status = False
        user.save()

    if doctor_obj is None:
        doctor_obj = doctor.objects.create(
            user=user,
            dob=data.get("dob") or None,
            gender=data.get("gender") or None,
            secondary_mobile_number=data.get("secondary_mobile_number") or "",
            application_status="draft",
            kyc_overall_status="incomplete",
            account_access_status="blocked",
            status="pending",
            is_approved=False,
            kyc_completed=False,
            kyc_verified=False,
        )
    else:
        doctor_obj.dob = data.get("dob") or doctor_obj.dob
        doctor_obj.gender = data.get("gender") or doctor_obj.gender
        doctor_obj.secondary_mobile_number = data.get("secondary_mobile_number") or doctor_obj.secondary_mobile_number

    specialty = (data.get("primary_specialization") or "").strip()
    valid_codes = {code for code, _ in SPECIALIZATION_CHOICES}
    if specialty:
        if specialty not in valid_codes:
            raise ValueError("Select a specialty from the approved list.")
        doctor_obj.primary_specialization = dict(SPECIALIZATION_CHOICES).get(specialty, specialty)
        Specialization.objects.filter(doctor=doctor_obj).delete()
        Specialization.objects.create(doctor=doctor_obj, specialization=specialty, is_primary=True)
        for extra in data.get("additional_specializations") or []:
            if extra in valid_codes and extra != specialty:
                Specialization.objects.create(doctor=doctor_obj, specialization=extra, is_primary=False)

    if data.get("city") or data.get("pincode") or data.get("address"):
        pincode = (data.get("pincode") or "").strip()
        if pincode and not PINCODE_RE.match(pincode):
            raise ValueError("Enter a valid six-digit Indian pincode.")
        DoctorAddress.objects.update_or_create(
            doctor=doctor_obj,
            defaults={
                "address": data.get("address") or "NA",
                "city": data.get("city") or "NA",
                "state": data.get("state") or "NA",
                "pincode": pincode or "NA",
            },
        )

    clinic_id = data.get("clinic_id")
    if clinic_id:
        clinic = Clinic.objects.filter(id=clinic_id).first()
        if clinic:
            doctor_obj.clinics.add(clinic)

    if pan or aadhaar:
        if pan and not PAN_RE.match(pan):
            raise ValueError("Enter a valid PAN number.")
        if aadhaar and not AADHAAR_RE.match(aadhaar):
            raise ValueError("Enter a valid 12-digit Aadhaar number.")
        if pan and aadhaar:
            try:
                GovernmentID.objects.update_or_create(
                    doctor=doctor_obj,
                    defaults={
                        "pan_card_number": pan,
                        "aadhar_card_number": aadhaar,
                    },
                )
            except IntegrityError as exc:
                raise ValueError("PAN or Aadhaar is already used by another application.") from exc

    if registration_number or data.get("medical_council"):
        try:
            Registration.objects.update_or_create(
                doctor=doctor_obj,
                defaults={
                    "medical_registration_number": registration_number or f"DRAFT-{doctor_obj.public_id}",
                    "medical_council": data.get("medical_council") or "",
                    "valid_upto": data.get("registration_valid_upto") or None,
                },
            )
        except IntegrityError as exc:
            raise ValueError("Medical registration number is already used by another application.") from exc

    education_items = data.get("education") or []
    if isinstance(education_items, str):
        import json

        education_items = json.loads(education_items)
    if education_items:
        keep_ids = []
        for index, item in enumerate(education_items):
            edu, _ = Education.objects.update_or_create(
                doctor=doctor_obj,
                qualification=item.get("qualification") or "",
                institute=item.get("institute") or "",
                year_of_completion=int(item.get("year_of_completion") or 0) or 2000,
                defaults={},
            )
            keep_ids.append(edu.id)
            uploaded = files.get(f"education_certificate_{index}") or files.get(f"education_{edu.id}")
            if uploaded:
                validate_upload(uploaded, max_bytes=MAX_CERT_BYTES)
                _store_version(doctor_obj, "education", uploaded, education=edu)
        Education.objects.filter(doctor=doctor_obj).exclude(id__in=keep_ids).delete()

    file_map = {
        "pan_card_file": ("pan", MAX_ID_BYTES),
        "aadhar_card_file": ("aadhaar", MAX_ID_BYTES),
        "registration_certificate": ("registration", MAX_CERT_BYTES),
    }
    for field, (kind, limit) in file_map.items():
        uploaded = files.get(field)
        if uploaded:
            validate_upload(uploaded, max_bytes=limit)
            _store_version(doctor_obj, kind, uploaded)

    doctor_obj.duplicate_warning = bool(identity_matches)
    doctor_obj.duplicate_details = identity_matches
    doctor_obj.kyc_overall_status = "pending_review" if documents_complete(doctor_obj) else "incomplete"
    doctor_obj.account_access_status = "blocked"
    doctor_obj.save()
    _record_event(doctor_obj, "draft_saved")
    return doctor_obj


@transaction.atomic
def submit_application(*, phone: str, data: dict, files: dict) -> doctor:
    doctor_obj = save_draft(phone=phone, data=data, files=files)
    missing = []
    if not data.get("first_name") or not data.get("email") or not data.get("dob") or not data.get("gender"):
        missing.append("personal details")
    if not data.get("primary_specialization"):
        missing.append("specialty")
    if not data.get("city") or not data.get("state") or not PINCODE_RE.match(str(data.get("pincode") or "")):
        missing.append("city, state, and pincode")
    if not data.get("pan_card_number") or not data.get("aadhar_card_number"):
        missing.append("PAN and Aadhaar numbers")
    if not data.get("medical_registration_number") or not data.get("medical_council"):
        missing.append("medical registration")
    if not documents_complete(doctor_obj):
        missing.append("mandatory documents")
    if not data.get("terms_conditions_accepted") or not data.get("data_storage_consent"):
        missing.append("required consents")
    if missing:
        raise ValueError("Application is incomplete: " + ", ".join(missing))

    doctor_obj.terms_and_conditions_acceptance = bool(data.get("terms_conditions_accepted"))
    doctor_obj.consent_for_data_storage = bool(data.get("data_storage_consent"))
    doctor_obj.digital_signature_consent = bool(data.get("digital_signature_consent"))
    doctor_obj.application_status = (
        "resubmitted" if doctor_obj.application_status == "correction_requested" else "submitted"
    )
    doctor_obj.kyc_overall_status = "pending_review"
    doctor_obj.kyc_completed = True
    doctor_obj.submitted_at = timezone.now()
    doctor_obj.sla_due_at = timezone.now() + timedelta(hours=SLA_HOURS)
    doctor_obj.account_access_status = "blocked"
    doctor_obj.status = "pending"
    doctor_obj.is_approved = False
    doctor_obj.user.is_active = False
    doctor_obj.user.status = False
    doctor_obj.user.save(update_fields=["is_active", "status"])
    doctor_obj.save()
    record_phase1_consents(doctor_obj)
    _record_event(doctor_obj, "submitted", details={"public_id": doctor_obj.public_id})
    return doctor_obj


def _related(doctor_obj, name):
    try:
        return getattr(doctor_obj, name)
    except Exception:
        return None


def serialize_application(doctor_obj) -> dict:
    address = _related(doctor_obj, "address")
    gov = _related(doctor_obj, "government_ids")
    registration = _related(doctor_obj, "registration")
    return {
        "id": str(doctor_obj.id),
        "application_reference": doctor_obj.public_id,
        "application_status": doctor_obj.application_status,
        "kyc_overall_status": doctor_obj.kyc_overall_status,
        "account_access_status": doctor_obj.account_access_status,
        "first_name": doctor_obj.user.first_name,
        "last_name": doctor_obj.user.last_name,
        "email": doctor_obj.user.email,
        "mobile": doctor_obj.user.username,
        "primary_specialization": doctor_obj.primary_specialization,
        "city": getattr(address, "city", None),
        "state": getattr(address, "state", None),
        "pincode": getattr(address, "pincode", None),
        "pan_card_number": mask_pan(getattr(gov, "pan_card_number", "")),
        "aadhar_card_number": mask_aadhaar(getattr(gov, "aadhar_card_number", "")),
        "medical_registration_number": getattr(registration, "medical_registration_number", None),
        "medical_council": getattr(registration, "medical_council", None),
        "documents": current_documents(doctor_obj),
        "duplicate_warning": doctor_obj.duplicate_warning,
        "correction_note": doctor_obj.correction_note,
        "submitted_at": doctor_obj.submitted_at.isoformat() if doctor_obj.submitted_at else None,
    }
