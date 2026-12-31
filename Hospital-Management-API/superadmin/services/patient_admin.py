"""Super Admin patient growth, directory, geography, and acquisition queries."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from django.db.models import Prefetch, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from clinic.models import Clinic
from doctor.models import doctor as Doctor
from patient_account.models import PatientAccount, PatientAddress, PatientProfile

try:
    from business_audit.services.business_audit_service import BusinessAuditService
except Exception:  # pragma: no cover
    BusinessAuditService = None

SOURCE_DOCTOR = "doctor"
SOURCE_CLINIC = "clinic"
SOURCE_SELF = "self"
SOURCE_UNKNOWN = "unknown"
SOURCE_LABELS = {
    SOURCE_DOCTOR: "Added by doctors",
    SOURCE_CLINIC: "Clinic staff added",
    SOURCE_SELF: "Self-registered",
    SOURCE_UNKNOWN: "Unknown",
}
UNKNOWN_PLACE = "Unknown"


def _audit_detail_view(account, actor) -> None:
    if BusinessAuditService is None:
        return
    try:
        BusinessAuditService.record(
            action="workflow.completed",
            event="superadmin.patient.detail_viewed",
            workflow_type="Marketplace",
            workflow_instance_id=str(account.id),
            category="Marketplace",
            domain="superadmin",
            service="patient_admin",
            operation="detail_view",
            resource_type="Workflow",
            resource_id=str(account.id),
            organization_id=str(account.id),
            status="Completed",
            outcome="Success",
            actor_type="Admin",
            user_id=str(actor.id) if actor else None,
            remarks="Super Admin viewed patient identity and acquisition fields.",
            validate_references=False,
        )
    except Exception:
        return


def account_queryset():
    return (
        PatientAccount.objects.select_related(
            "user",
            "created_by",
            "created_by__doctor",
            "created_by__helpdesk_profile",
            "created_by__helpdesk_profile__clinic",
            "created_by__doctor__address",
        )
        .prefetch_related(
            Prefetch("profiles", queryset=PatientProfile.objects.order_by("created_at")),
            Prefetch("addresses", queryset=PatientAddress.objects.order_by("created_at")),
            "created_by__doctor__clinics",
        )
        .order_by("-created_at")
    )


def _has_related(user, attr: str):
    if user is None:
        return None
    try:
        return getattr(user, attr)
    except Exception:
        return None


def infer_source(account: PatientAccount) -> str:
    creator = account.created_by
    if _has_related(creator, "doctor") is not None:
        return SOURCE_DOCTOR
    if _has_related(creator, "helpdesk_profile") is not None:
        return SOURCE_CLINIC
    if creator is not None and creator.id == account.user_id:
        return SOURCE_SELF
    if creator is None and (account.onboarding_source or "") == SOURCE_SELF:
        return SOURCE_SELF
    return SOURCE_UNKNOWN


def _creator_name(account: PatientAccount) -> str | None:
    creator = account.created_by
    if creator is None:
        return None
    doctor_profile = _has_related(creator, "doctor")
    if doctor_profile is not None:
        return doctor_profile.get_name.strip() or creator.get_full_name() or creator.username
    helpdesk = _has_related(creator, "helpdesk_profile")
    if helpdesk is not None:
        return creator.get_full_name() or creator.username
    if creator.id == account.user_id:
        return "Self"
    return creator.get_full_name() or creator.username


def _self_profile(account: PatientAccount) -> PatientProfile | None:
    profiles = list(account.profiles.all())
    for profile in profiles:
        if profile.relation == "self":
            return profile
    return profiles[0] if profiles else None


def _address_has_place(address: PatientAddress) -> bool:
    return bool((address.city or "").strip() or (address.pincode or "").strip())


def primary_address(account: PatientAccount) -> PatientAddress | None:
    addresses = list(account.addresses.all())
    for address in addresses:
        if address.address_type == PatientAddress.HOME and _address_has_place(address):
            return address
    for address in addresses:
        if _address_has_place(address):
            return address
    return None


def _place(value: str | None) -> str:
    text = (value or "").strip()
    return text or UNKNOWN_PLACE


def geography_for(account: PatientAccount) -> dict:
    address = primary_address(account)
    if address is None:
        return {"state": UNKNOWN_PLACE, "city": UNKNOWN_PLACE, "pincode": UNKNOWN_PLACE}
    return {
        "state": _place(address.state),
        "city": _place(address.city),
        "pincode": _place(address.pincode),
    }


def _mapped_clinic(account: PatientAccount):
    if infer_source(account) != SOURCE_DOCTOR:
        return None
    doctor_profile = _has_related(account.created_by, "doctor")
    if doctor_profile is None:
        return None
    clinics = list(doctor_profile.clinics.all())
    if len(clinics) == 1:
        return clinics[0]
    return None


def _staff_clinic(account: PatientAccount):
    if infer_source(account) != SOURCE_CLINIC:
        return None
    helpdesk = _has_related(account.created_by, "helpdesk_profile")
    if helpdesk is None:
        return None
    return helpdesk.clinic


def serialize_directory_row(account: PatientAccount) -> dict:
    profile = _self_profile(account)
    place = geography_for(account)
    source = infer_source(account)
    return {
        "id": str(account.id),
        "name": profile.get_full_name().strip() if profile else None,
        "public_id": profile.public_id if profile else None,
        "mobile": account.user.username if account.user_id else None,
        "city": None if place["city"] == UNKNOWN_PLACE else place["city"],
        "pincode": None if place["pincode"] == UNKNOWN_PLACE else place["pincode"],
        "source": source,
        "source_label": SOURCE_LABELS[source],
        "creator_name": _creator_name(account),
        "created_at": account.created_at.isoformat() if account.created_at else None,
        "is_active": account.is_active,
        "profile_count": account.profiles.count() if hasattr(account, "profiles") else 0,
    }


def serialize_detail(account: PatientAccount, actor=None) -> dict:
    _audit_detail_view(account, actor)
    row = serialize_directory_row(account)
    place = geography_for(account)
    row.update(
        {
            "state": None if place["state"] == UNKNOWN_PLACE else place["state"],
            "onboarding_source": account.onboarding_source,
            "profiles": [
                {
                    "id": str(profile.id),
                    "public_id": profile.public_id,
                    "name": profile.get_full_name().strip(),
                    "relation": profile.relation,
                    "is_active": profile.is_active,
                }
                for profile in account.profiles.all()
            ],
        }
    )
    return row


def _matches_search(account: PatientAccount, search: str) -> bool:
    needle = search.strip().lower()
    if not needle:
        return True
    row = serialize_directory_row(account)
    haystacks = [
        row["id"],
        row["name"] or "",
        row["public_id"] or "",
        row["mobile"] or "",
        row["city"] or "",
        row["pincode"] or "",
        (row["created_at"] or "")[:10],
    ]
    return any(needle in str(value).lower() for value in haystacks)


def filtered_accounts(params) -> list[PatientAccount]:
    qs = account_queryset()
    search = (params.get("search") or "").strip()
    source = (params.get("source") or "").strip().lower()
    city = (params.get("city") or "").strip().lower()
    pincode = (params.get("pincode") or "").strip()
    active = (params.get("active") or params.get("is_active") or "").strip().lower()
    registered_on = parse_date((params.get("registered_on") or params.get("created_at") or "").strip())

    if search:
        qs = qs.filter(
            Q(user__username__icontains=search)
            | Q(profiles__first_name__icontains=search)
            | Q(profiles__last_name__icontains=search)
            | Q(profiles__public_id__icontains=search)
            | Q(addresses__city__icontains=search)
            | Q(addresses__pincode__icontains=search)
            | Q(id__icontains=search)
        ).distinct()
    if active in {"true", "1", "active"}:
        qs = qs.filter(is_active=True)
    elif active in {"false", "0", "inactive"}:
        qs = qs.filter(is_active=False)
    if registered_on:
        qs = qs.filter(created_at__date=registered_on)

    rows = list(qs)
    if search:
        rows = [account for account in rows if _matches_search(account, search)]
    if source in SOURCE_LABELS:
        rows = [account for account in rows if infer_source(account) == source]
    if city:
        rows = [account for account in rows if geography_for(account)["city"].lower() == city]
    if pincode:
        rows = [account for account in rows if geography_for(account)["pincode"] == pincode]
    return rows


def get_account(account_id):
    try:
        return account_queryset().get(pk=account_id)
    except (PatientAccount.DoesNotExist, ValueError, TypeError):
        return None


def overview_payload() -> dict:
    accounts = list(account_queryset())
    buckets = {SOURCE_DOCTOR: 0, SOURCE_CLINIC: 0, SOURCE_SELF: 0, SOURCE_UNKNOWN: 0}
    city_counts: dict[str, int] = defaultdict(int)
    active = 0
    inactive = 0
    family_profiles = 0
    for account in accounts:
        source = infer_source(account)
        buckets[source] += 1
        if account.is_active:
            active += 1
        else:
            inactive += 1
        family_profiles += account.profiles.count()
        city_counts[geography_for(account)["city"]] += 1

    total = len(accounts)
    top_cities = []
    for city, count in sorted(city_counts.items(), key=lambda item: (-item[1], item[0]))[:10]:
        share = round((count / total) * 100, 1) if total else 0
        top_cities.append({"city": city, "count": count, "share": share})

    return {
        "total_accounts": total,
        "family_profiles": family_profiles,
        "added_by_doctors": buckets[SOURCE_DOCTOR],
        "clinic_staff_added": buckets[SOURCE_CLINIC],
        "self_registered": buckets[SOURCE_SELF],
        "unknown_source": buckets[SOURCE_UNKNOWN],
        "active": active,
        "inactive": inactive,
        "top_cities": top_cities,
    }


def geography_payload(params) -> dict:
    accounts = filtered_accounts(params)
    states: dict[str, dict] = {}
    cities: dict[tuple[str, str], dict] = {}
    pincodes: dict[tuple[str, str, str], dict] = {}

    def _bucket():
        return {
            "count": 0,
            SOURCE_DOCTOR: 0,
            SOURCE_CLINIC: 0,
            SOURCE_SELF: 0,
            SOURCE_UNKNOWN: 0,
        }

    for account in accounts:
        place = geography_for(account)
        source = infer_source(account)
        state_row = states.setdefault(place["state"], {"state": place["state"], **_bucket()})
        city_key = (place["state"], place["city"])
        city_row = cities.setdefault(city_key, {"state": place["state"], "city": place["city"], **_bucket()})
        pin_key = (place["state"], place["city"], place["pincode"])
        pin_row = pincodes.setdefault(
            pin_key,
            {"state": place["state"], "city": place["city"], "pincode": place["pincode"], **_bucket()},
        )
        for row in (state_row, city_row, pin_row):
            row["count"] += 1
            row[source] += 1

    def _sorted(rows):
        return sorted(rows, key=lambda item: (-item["count"], item.get("city") or item.get("state") or ""))

    return {
        "total_accounts": len(accounts),
        "states": _sorted(states.values()),
        "cities": _sorted(cities.values()),
        "pincodes": _sorted(pincodes.values()),
    }


def _doctor_affiliation(doctor_profile: Doctor) -> str:
    clinics = list(doctor_profile.clinics.all())
    if len(clinics) == 1:
        return clinics[0].name
    if len(clinics) > 1:
        return "Multiple clinics"
    return "—"


def _doctor_city(doctor_profile: Doctor) -> str | None:
    address = _has_related(doctor_profile, "address")
    if address is None:
        return None
    city = (address.city or "").strip()
    if not city or city == "NA":
        return None
    return city


def doctor_acquisition_rows(params) -> list[dict]:
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    week_start = now - timedelta(days=7)
    search = (params.get("search") or "").strip().lower()
    grouped: dict[str, dict] = {}

    for account in account_queryset():
        if infer_source(account) != SOURCE_DOCTOR:
            continue
        doctor_profile = _has_related(account.created_by, "doctor")
        if doctor_profile is None:
            continue
        key = str(doctor_profile.id)
        row = grouped.get(key)
        if row is None:
            row = {
                "id": key,
                "name": doctor_profile.get_name.strip(),
                "specialty": doctor_profile.primary_specialization or "General",
                "clinic_affiliation": _doctor_affiliation(doctor_profile),
                "city": _doctor_city(doctor_profile),
                "total_added": 0,
                "this_month": 0,
                "last_7_days": 0,
                "active": 0,
                "inactive": 0,
            }
            grouped[key] = row
        row["total_added"] += 1
        if account.created_at and account.created_at >= month_start:
            row["this_month"] += 1
        if account.created_at and account.created_at >= week_start:
            row["last_7_days"] += 1
        if account.is_active:
            row["active"] += 1
        else:
            row["inactive"] += 1

    rows = list(grouped.values())
    if search:
        rows = [
            row
            for row in rows
            if search in (row["name"] or "").lower()
            or search in (row["specialty"] or "").lower()
            or search in (row["clinic_affiliation"] or "").lower()
            or search in (row["city"] or "").lower()
        ]
    return sorted(rows, key=lambda item: (-item["total_added"], item["name"] or ""))


def get_doctor(doctor_id):
    try:
        return Doctor.objects.select_related("user", "address").prefetch_related("clinics").get(pk=doctor_id)
    except (Doctor.DoesNotExist, ValueError, TypeError):
        return None


def doctor_detail_payload(doctor_profile: Doctor, params) -> dict:
    accounts = [
        account
        for account in filtered_accounts(params)
        if infer_source(account) == SOURCE_DOCTOR
        and _has_related(account.created_by, "doctor") is not None
        and str(account.created_by.doctor.id) == str(doctor_profile.id)
    ]
    return {
        "id": str(doctor_profile.id),
        "name": doctor_profile.get_name.strip(),
        "specialty": doctor_profile.primary_specialization or "General",
        "clinic_affiliation": _doctor_affiliation(doctor_profile),
        "city": _doctor_city(doctor_profile),
        "total_added": len(accounts),
        "patients": [serialize_directory_row(account) for account in accounts],
    }


def clinic_acquisition_rows(params) -> list[dict]:
    search = (params.get("search") or "").strip().lower()
    city_filter = (params.get("city") or "").strip().lower()
    grouped: dict[str, dict] = {}

    def _row_for(clinic: Clinic) -> dict:
        key = str(clinic.id)
        row = grouped.get(key)
        if row is None:
            address = _has_related(clinic, "address")
            city = None
            if address is not None:
                value = (address.city or "").strip()
                city = None if not value or value == "NA" else value
            row = {
                "id": key,
                "name": clinic.name,
                "city": city,
                "clinic_staff_added": 0,
                "doctor_mapped": 0,
                "total_associated": 0,
            }
            grouped[key] = row
        return row

    clinics = {str(clinic.id): clinic for clinic in Clinic.objects.select_related("address")}
    for account in account_queryset():
        staff_clinic = _staff_clinic(account)
        if staff_clinic is not None:
            clinic = clinics.get(str(staff_clinic.id), staff_clinic)
            row = _row_for(clinic)
            row["clinic_staff_added"] += 1
            continue
        mapped = _mapped_clinic(account)
        if mapped is not None:
            clinic = clinics.get(str(mapped.id), mapped)
            row = _row_for(clinic)
            row["doctor_mapped"] += 1

    rows = []
    for row in grouped.values():
        row["total_associated"] = row["clinic_staff_added"] + row["doctor_mapped"]
        if search and search not in (row["name"] or "").lower() and search not in (row["city"] or "").lower():
            continue
        if city_filter and (row["city"] or "").lower() != city_filter:
            continue
        rows.append(row)
    return sorted(rows, key=lambda item: (-item["total_associated"], item["name"] or ""))


def paginate(rows: list, page: int, page_size: int) -> dict:
    total = len(rows)
    start = (page - 1) * page_size
    return {
        "count": total,
        "page": page,
        "page_size": page_size,
        "results": rows[start : start + page_size],
    }
