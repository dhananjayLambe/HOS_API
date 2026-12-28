"""Pure presentation helpers for lab orders list rows."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from django.db.models import Q
from django.utils import timezone

from consultations_core.models.investigation import InvestigationItem, InvestigationUrgency
from diagnostics_engine.domain.investigation_resolution import service_is_home_collection_eligible
from diagnostics_engine.domain.reports import get_active_report_for_line
from diagnostics_engine.models.choices import ReportLifecycleStatus
from labs.api.services.lab_order_booking import payment_payload_for_assignment
from labs.api.services.lab_order_booking_address import (
    address_defaults_for_assignment,
    booking_address_for_order,
    format_patient_address,
    list_patient_addresses_for_order,
    serialize_patient_address,
)
from labs.api.services.lab_order_booking_slot import (
    booking_slot_for_order,
    format_preferred_slot_label,
    preferred_slot_payload_for_order,
)
from labs.choices.tracking import SampleStatus
from labs.models.branch_pricing import BranchServicePricing


API_URGENCY_STAT = "STAT"
API_URGENCY_URGENT = "URGENT"
API_URGENCY_ROUTINE = "ROUTINE"

_URGENCY_RANK = {
    InvestigationUrgency.ROUTINE: 0,
    InvestigationUrgency.URGENT: 1,
    InvestigationUrgency.STAT: 2,
}

_API_FROM_INVESTIGATION = {
    InvestigationUrgency.ROUTINE: API_URGENCY_ROUTINE,
    InvestigationUrgency.URGENT: API_URGENCY_URGENT,
    InvestigationUrgency.STAT: API_URGENCY_STAT,
}

_SAMPLE_RANK = {
    SampleStatus.COLLECTED: 1,
    SampleStatus.IN_TRANSIT: 2,
    SampleStatus.RECEIVED: 3,
    SampleStatus.PROCESSING: 4,
    SampleStatus.COMPLETED: 5,
    SampleStatus.REJECTED: 0,
}

_PLACEHOLDER_PHONE_VALUES = {"", "na", "n/a", "none", "-", "null"}

_REPORT_RANK = {
    ReportLifecycleStatus.PENDING: 1,
    ReportLifecycleStatus.IN_PROGRESS: 2,
    ReportLifecycleStatus.READY: 3,
    ReportLifecycleStatus.DELIVERED: 4,
    ReportLifecycleStatus.REJECTED: 0,
}


def api_urgency_from_investigation(value: str | None) -> str:
    if not value:
        return API_URGENCY_ROUTINE
    return _API_FROM_INVESTIGATION.get(value, API_URGENCY_ROUTINE)


def investigation_urgency_for_filter(api_urgency: str) -> str | None:
    mapping = {
        API_URGENCY_STAT: InvestigationUrgency.STAT,
        API_URGENCY_URGENT: InvestigationUrgency.URGENT,
        API_URGENCY_ROUTINE: InvestigationUrgency.ROUTINE,
    }
    return mapping.get(api_urgency.upper()) if api_urgency else None


def collection_type_from_mode(mode: str | None) -> str:
    return "HOME" if (mode or "lab") == "home" else "VISIT"


def _active_branch_pricing(branch, service):
    if branch is None or service is None:
        return None
    today = timezone.now().date()
    return (
        BranchServicePricing.objects.filter(
            branch=branch,
            service=service,
            is_active=True,
            is_available=True,
            valid_from__lte=today,
        )
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=today))
        .order_by("-valid_from")
        .first()
    )


def _money_label(value) -> str:
    if value is None or value == "":
        return ""
    return f"{value:.2f}"


def tests_for_order(order) -> list[dict[str, Any]]:
    """Per executable test: name, home eligibility, category, selling price, and TAT."""
    branch = getattr(order, "branch", None)
    rows: list[dict[str, Any]] = []
    for line in order.test_lines.all():
        if not line.service_id:
            continue
        service = line.service
        pricing = _active_branch_pricing(branch, service)
        selling_price = ""
        if pricing is not None:
            selling_price = _money_label(pricing.selling_price)
        elif getattr(line, "order_item", None) is not None:
            selling_price = _money_label(line.order_item.price_snapshot)
        tat_hours = None
        if pricing is not None and pricing.report_delivery_hours:
            tat_hours = pricing.report_delivery_hours
        elif getattr(service, "tat_hours_default", None):
            tat_hours = service.tat_hours_default
        category = ""
        if getattr(service, "category_id", None) and service.category is not None:
            category = service.category.name or ""
        rows.append(
            {
                "name": service.name,
                "is_home_collection_eligible": service_is_home_collection_eligible(service, branch),
                "category": category,
                "selling_price": selling_price,
                "tat_hours": tat_hours,
                "tat_label": f"{tat_hours}h" if tat_hours else "",
            }
        )
    return rows


def format_address_snapshot(snapshot: dict[str, Any] | None) -> str:
    if not snapshot:
        return ""
    parts = [
        snapshot.get("address_line_1") or snapshot.get("line1") or "",
        snapshot.get("address_line_2") or snapshot.get("line2") or "",
        snapshot.get("landmark") or "",
        snapshot.get("city") or "",
        snapshot.get("state") or "",
        snapshot.get("pincode") or "",
    ]
    return ", ".join(p for p in parts if p).strip()


def slot_label_for_order(order) -> str:
    mode = order.sample_collection_mode or "lab"
    if mode == "home":
        collection = getattr(order, "collection_request", None)
        if collection is not None:
            slot_date = collection.preferred_date
            slot_text = (collection.preferred_slot or "").strip()
            if slot_date and slot_text:
                return f"{slot_date.strftime('%d %b %Y')} {slot_text}"
            if slot_text:
                return slot_text
    else:
        visit = getattr(order, "visit_appointment", None)
        if visit is not None:
            slot_text = (visit.appointment_slot or "").strip()
            if visit.appointment_date and slot_text:
                return f"{visit.appointment_date.strftime('%d %b %Y')} {slot_text}"
            if slot_text:
                return slot_text

    booking = booking_slot_for_order(order)
    if booking:
        return format_preferred_slot_label(booking["preferred_date"], booking["preferred_slot"])

    if order.scheduled_at:
        local = timezone.localtime(order.scheduled_at)
        return local.strftime("%d %b %Y %I:%M %p")
    return "—"


def compute_order_urgency(
    order,
    investigations_by_item_id: dict[str, InvestigationItem],
) -> str:
    best_rank = -1
    best_api = API_URGENCY_ROUTINE
    items = order.items.all() if hasattr(order, "_prefetched_objects_cache") else order.items.filter(
        deleted_at__isnull=True
    )
    for oi in items:
        inv_id = (oi.metadata_snapshot or {}).get("investigation_item_id")
        if not inv_id:
            continue
        inv = investigations_by_item_id.get(str(inv_id))
        if inv is None:
            continue
        rank = _URGENCY_RANK.get(inv.urgency, 0)
        if rank > best_rank:
            best_rank = rank
            best_api = api_urgency_from_investigation(inv.urgency)
    return best_api


def aggregate_sample_status(order) -> str | None:
    statuses: list[str] = []
    for line in order.test_lines.all():
        tracking = getattr(line, "sample_tracking", None)
        if tracking is not None:
            statuses.append(tracking.sample_status)
    if not statuses:
        return None
    return max(statuses, key=lambda s: _SAMPLE_RANK.get(s, 0))


def aggregate_report_status(order) -> str | None:
    statuses: list[str] = []
    for line in order.test_lines.all():
        report = get_active_report_for_line(line)
        if report and report.status:
            statuses.append(report.status)
    if not statuses:
        return None
    return max(statuses, key=lambda s: _REPORT_RANK.get(s, 0))


def doctor_display_name(doctor) -> str:
    if doctor is None:
        return ""
    user = getattr(doctor, "user", None)
    if user is None:
        return ""
    full = user.get_full_name()
    return full.strip() or user.username


def patient_gender_display(profile) -> str:
    if profile is None or not profile.gender:
        return ""
    return profile.gender.title()


def usable_clinic_phone(value: str | None) -> str:
    raw = (value or "").strip()
    if raw.lower() in _PLACEHOLDER_PHONE_VALUES:
        return ""
    return raw


def clinic_phone_from_clinic(clinic) -> str:
    if clinic is None:
        return ""
    return usable_clinic_phone(getattr(clinic, "contact_number_primary", "")) or usable_clinic_phone(
        getattr(clinic, "contact_number_secondary", "")
    )


@dataclass(frozen=True)
class LabOrderListRowDTO:
    id: str
    order_number: str
    assignment_id: str
    patient_name: str
    patient_phone: str
    patient_age: int | None
    patient_gender: str
    patient_address: str
    doctor_name: str
    clinic_name: str
    clinic_phone: str
    test_names: list[str]
    tests: list[dict[str, Any]]
    collection_type: str
    preferred_slot_label: str
    preferred_date: str | None
    preferred_slot: str | None
    urgency: str
    status: str
    created_at: datetime
    assigned_at: datetime
    accepted_at: datetime | None
    rejected_at: datetime | None
    rejection_reason: str | None
    sample_status: str | None
    report_status: str | None
    home_collection: bool
    patient_addresses: list[dict[str, Any]] = field(default_factory=list)
    booking_address: dict[str, Any] | None = None
    address_defaults: dict[str, str] = field(default_factory=dict)
    payment: dict[str, Any] = field(default_factory=dict)
    patient_agreed_to_booking: bool = False
    patient_agreed_amount: str | None = None


def build_list_row_dto(assignment, investigations_by_item_id: dict[str, InvestigationItem]) -> LabOrderListRowDTO:
    order = assignment.diagnostic_order
    profile = order.patient_profile
    user = profile.account.user if profile and profile.account_id else None
    clinic_name = ""
    clinic_phone = ""
    if order.consultation_id and order.consultation:
        encounter = order.consultation.encounter
        if encounter and encounter.clinic_id:
            clinic_name = encounter.clinic.name
            clinic_phone = clinic_phone_from_clinic(encounter.clinic)

    tests = tests_for_order(order)
    test_names = [row["name"] for row in tests]
    collection_type = collection_type_from_mode(order.sample_collection_mode)
    slot_payload = preferred_slot_payload_for_order(order)
    booking_address = booking_address_for_order(order)
    patient_addresses = [serialize_patient_address(addr) for addr in list_patient_addresses_for_order(order)]
    address = format_patient_address(booking_address) if booking_address else ""
    if not address and collection_type == "HOME":
        collection = getattr(order, "collection_request", None)
        if collection is not None:
            address = format_address_snapshot(collection.address_snapshot)

    return LabOrderListRowDTO(
        id=str(order.id),
        order_number=order.order_number,
        assignment_id=str(assignment.id),
        patient_name=profile.get_full_name() if profile else "",
        patient_phone=getattr(user, "username", "") or "",
        patient_age=profile.age if profile else None,
        patient_gender=patient_gender_display(profile),
        patient_address=address,
        doctor_name=doctor_display_name(order.doctor),
        clinic_name=clinic_name,
        clinic_phone=clinic_phone,
        test_names=test_names,
        tests=tests,
        collection_type=collection_type,
        preferred_slot_label=slot_label_for_order(order),
        preferred_date=slot_payload["preferred_date"],
        preferred_slot=slot_payload["preferred_slot"],
        urgency=compute_order_urgency(order, investigations_by_item_id),
        status=assignment.status,
        created_at=assignment.assigned_at,
        assigned_at=assignment.assigned_at,
        accepted_at=assignment.accepted_at,
        rejected_at=assignment.rejected_at,
        rejection_reason=assignment.rejection_reason,
        sample_status=aggregate_sample_status(order),
        report_status=aggregate_report_status(order),
        home_collection=collection_type == "HOME",
        patient_addresses=patient_addresses,
        booking_address=booking_address,
        address_defaults=address_defaults_for_assignment(assignment, booking_address),
        **payment_payload_for_assignment(assignment),
    )
