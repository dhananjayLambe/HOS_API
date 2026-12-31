"""Super Admin read-only sample collection monitoring."""

from __future__ import annotations

from datetime import datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from diagnostics_engine.models.orders import DiagnosticOrder, DiagnosticOrderTestLine
from labs.choices.tracking import SampleStatus
from labs.choices.workflow import AppointmentStatus, CollectionStatus, LabAssignmentStatus
from labs.models.lab_auth import LabOrganization
from labs.models.lab_tracking import LabSampleTracking
from labs.models.lab_workflow import (
    LabCollectionRequest,
    LabOrderAssignment,
    LabOrderTestExecution,
    LabVisitAppointment,
)

NOT_RECORDED = "Not recorded"
OPEN_COLLECTION_STATUSES = {
    CollectionStatus.PENDING,
    CollectionStatus.ASSIGNED,
    CollectionStatus.IN_PROGRESS,
}
UNFINISHED_VISIT_STATUSES = {
    AppointmentStatus.PENDING,
    AppointmentStatus.CONFIRMED,
    AppointmentStatus.CHECKED_IN,
    AppointmentStatus.RESCHEDULED,
}
DELAYED_VISIT_STATUSES = {
    AppointmentStatus.PENDING,
    AppointmentStatus.CONFIRMED,
    AppointmentStatus.RESCHEDULED,
}


def _iso(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _recorded(value):
    if value is None:
        return NOT_RECORDED
    if isinstance(value, str) and not value.strip():
        return NOT_RECORDED
    return value


def _tz():
    return timezone.get_current_timezone()


def period_dates(params):
    period = (params.get("period") or params.get("date") or "").strip().lower()
    today = timezone.localdate()
    if period in {"", "all"}:
        date_from = parse_date((params.get("date_from") or "").strip())
        date_to = parse_date((params.get("date_to") or "").strip())
        return date_from, date_to
    if period == "today":
        return today, today
    if period == "yesterday":
        day = today - timedelta(days=1)
        return day, day
    if period in {"week", "this_week"}:
        return today - timedelta(days=today.weekday()), today
    if period in {"month", "this_month"}:
        return today.replace(day=1), today
    if period == "last_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        return last_prev.replace(day=1), last_prev
    if period == "custom":
        return parse_date((params.get("date_from") or "").strip()), parse_date((params.get("date_to") or "").strip())
    return None, None


def mask_phone(value: str | None) -> str | None:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if len(digits) >= 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) >= 10:
        digits = digits[-10:]
        return f"{digits[:2]}XXXX{digits[-4:]}"
    if not digits:
        return None
    return "XXXX"


def paginate(rows: list, page: int, page_size: int) -> dict:
    total = len(rows)
    start = (page - 1) * page_size
    return {
        "count": total,
        "page": page,
        "page_size": page_size,
        "results": rows[start : start + page_size],
    }


def _patient_phone(order) -> str | None:
    profile = getattr(order, "patient_profile", None)
    account = getattr(profile, "account", None) if profile else None
    user = getattr(account, "user", None) if account else None
    return mask_phone(getattr(user, "username", None) if user else None)


def _patient_name(order) -> str | None:
    profile = getattr(order, "patient_profile", None)
    if profile is None:
        return None
    return profile.get_full_name()


def _lab_name(branch) -> str | None:
    if branch is None:
        return None
    org = branch.organization
    return org.display_name or org.organization_name


def _phlebotomist_name(staff) -> str:
    if staff is None:
        return NOT_RECORDED
    user = getattr(staff, "user", None)
    if user is None:
        return NOT_RECORDED
    name = (user.get_full_name() or "").strip()
    return name or user.username or NOT_RECORDED


def collection_queryset():
    return LabCollectionRequest.objects.filter(is_deleted=False).select_related(
        "lab_branch",
        "lab_branch__organization",
        "assigned_phlebotomist",
        "assigned_phlebotomist__user",
        "assigned_by",
        "diagnostic_order",
        "diagnostic_order__patient_profile",
        "diagnostic_order__patient_profile__account",
        "diagnostic_order__patient_profile__account__user",
        "diagnostic_order__lab_assignment",
    )


def visit_queryset():
    return LabVisitAppointment.objects.filter(is_deleted=False).select_related(
        "lab_branch",
        "lab_branch__organization",
        "diagnostic_order",
        "diagnostic_order__patient_profile",
        "diagnostic_order__patient_profile__account",
        "diagnostic_order__patient_profile__account__user",
        "diagnostic_order__lab_assignment",
    )


def _day_bounds(day):
    start = timezone.make_aware(datetime.combine(day, time.min), _tz())
    end = start + timedelta(days=1)
    return start, end


def _apply_date(qs, params, field):
    date_from, date_to = period_dates(params)
    if field == "created_at":
        if date_from:
            qs = qs.filter(created_at__gte=_day_bounds(date_from)[0])
        if date_to:
            qs = qs.filter(created_at__lt=_day_bounds(date_to)[1])
        return qs
    if date_from:
        qs = qs.filter(**{f"{field}__gte": date_from})
    if date_to:
        qs = qs.filter(**{f"{field}__lte": date_to})
    return qs


def filtered_collections(params):
    date_field = "created_at" if (params.get("date_field") or "").strip().lower() == "created" else "preferred_date"
    qs = _apply_date(collection_queryset(), params, date_field)
    status_filter = (params.get("status") or "").strip().upper()
    if status_filter:
        qs = qs.filter(collection_status=status_filter)
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        qs = qs.filter(lab_branch__organization_id=lab_id)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(diagnostic_order__order_number__icontains=search)
            | Q(diagnostic_order__patient_profile__first_name__icontains=search)
            | Q(diagnostic_order__patient_profile__last_name__icontains=search)
            | Q(lab_branch__branch_name__icontains=search)
            | Q(lab_branch__organization__organization_name__icontains=search)
        )
    return qs.order_by("-preferred_date", "-created_at")


def filtered_visits(params):
    qs = _apply_date(visit_queryset(), params, "appointment_date")
    status_filter = (params.get("status") or "").strip().upper()
    if status_filter:
        qs = qs.filter(status=status_filter)
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        qs = qs.filter(lab_branch__organization_id=lab_id)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(diagnostic_order__order_number__icontains=search)
            | Q(diagnostic_order__patient_profile__first_name__icontains=search)
            | Q(diagnostic_order__patient_profile__last_name__icontains=search)
            | Q(lab_branch__branch_name__icontains=search)
            | Q(lab_branch__organization__organization_name__icontains=search)
        )
    return qs.order_by("-appointment_date", "-created_at")


def _failure_reason(collection: LabCollectionRequest) -> str:
    meta = collection.metadata or {}
    return _recorded(meta.get("failure_reason") or collection.internal_notes)


def serialize_collection(collection: LabCollectionRequest) -> dict:
    order = collection.diagnostic_order
    assignment = getattr(order, "lab_assignment", None) if order else None
    return {
        "id": str(collection.id),
        "order_id": str(order.id) if order else None,
        "order_number": order.order_number if order else None,
        "order_href": f"/super-admin-dashboard/orders/{order.id}/" if order else None,
        "patient_name": _patient_name(order),
        "patient_phone": _patient_phone(order),
        "lab_id": str(collection.lab_branch.organization_id),
        "lab_name": _lab_name(collection.lab_branch),
        "branch_id": str(collection.lab_branch_id),
        "branch_name": collection.lab_branch.branch_name,
        "collection_status": collection.collection_status,
        "assignment_status": assignment.status if assignment else None,
        "preferred_date": _iso(collection.preferred_date),
        "preferred_slot": collection.preferred_slot,
        "confirmed_date": _recorded(_iso(collection.confirmed_date)),
        "confirmed_slot": _recorded(collection.confirmed_slot),
        "phlebotomist": _phlebotomist_name(collection.assigned_phlebotomist),
        "assigned_at": _recorded(_iso(collection.assigned_at)),
        "in_progress_at": _recorded(_iso(collection.in_progress_at)),
        "collected_at": _recorded(_iso(collection.collected_at)),
        "failed_at": _recorded(_iso(collection.failed_at)),
        "cancelled_at": _recorded(_iso(collection.cancelled_at)),
        "failure_reason": _failure_reason(collection) if collection.collection_status == CollectionStatus.FAILED else NOT_RECORDED,
        "cancellation_reason": _recorded(collection.cancellation_reason),
        "retry_count": collection.retry_count,
        "address_snapshot": collection.address_snapshot or {},
        "collection_type": collection.collection_type,
    }


def serialize_visit(visit: LabVisitAppointment) -> dict:
    order = visit.diagnostic_order
    assignment = getattr(order, "lab_assignment", None) if order else None
    meta = visit.metadata or {}
    return {
        "id": str(visit.id),
        "order_id": str(order.id) if order else None,
        "order_number": order.order_number if order else None,
        "order_href": f"/super-admin-dashboard/orders/{order.id}/" if order else None,
        "patient_name": _patient_name(order),
        "patient_phone": _patient_phone(order),
        "lab_id": str(visit.lab_branch.organization_id),
        "lab_name": _lab_name(visit.lab_branch),
        "branch_id": str(visit.lab_branch_id),
        "branch_name": visit.lab_branch.branch_name,
        "status": visit.status,
        "assignment_status": assignment.status if assignment else None,
        "appointment_date": _iso(visit.appointment_date),
        "appointment_slot": visit.appointment_slot,
        "confirmed_at": _recorded(_iso(visit.confirmed_at)),
        "checked_in_at": _recorded(_iso(visit.checked_in_at)),
        "completed_at": _recorded(_iso(visit.completed_at)),
        "no_show_at": _recorded(_iso(visit.no_show_at)),
        "cancelled_at": _recorded(_iso(visit.cancelled_at)),
        "no_show_reason": _recorded(meta.get("no_show_reason")),
        "cancellation_reason": _recorded(visit.cancellation_reason),
    }


def overview_payload(params) -> dict:
    overview_params = {
        "period": params.get("period") or params.get("date") or "",
        "date_from": params.get("date_from") or "",
        "date_to": params.get("date_to") or "",
        "date_field": params.get("date_field") or "",
    }
    collections = list(filtered_collections(overview_params))
    visits = list(filtered_visits(overview_params))
    collection_counts = {status: 0 for status, _label in CollectionStatus.choices}
    visit_counts = {status: 0 for status, _label in AppointmentStatus.choices}
    for row in collections:
        collection_counts[row.collection_status] = collection_counts.get(row.collection_status, 0) + 1
    for row in visits:
        visit_counts[row.status] = visit_counts.get(row.status, 0) + 1
    tracking_count = LabSampleTracking.objects.filter(is_deleted=False).count()
    receipt_count = LabSampleTracking.objects.filter(is_deleted=False, received_at_lab__isnull=False).count()
    rejected_count = LabSampleTracking.objects.filter(is_deleted=False, sample_status=SampleStatus.REJECTED).count()
    return {
        "home_collections": len(collections),
        "lab_visits": len(visits),
        "pending_collections": collection_counts[CollectionStatus.PENDING],
        "assigned_collections": collection_counts[CollectionStatus.ASSIGNED],
        "active_collections": collection_counts[CollectionStatus.IN_PROGRESS],
        "collected": collection_counts[CollectionStatus.COLLECTED],
        "failed_collections": collection_counts[CollectionStatus.FAILED],
        "cancelled_collections": collection_counts[CollectionStatus.CANCELLED],
        "scheduled_visits": visit_counts[AppointmentStatus.PENDING] + visit_counts[AppointmentStatus.RESCHEDULED],
        "confirmed_visits": visit_counts[AppointmentStatus.CONFIRMED],
        "checked_in_visits": visit_counts[AppointmentStatus.CHECKED_IN],
        "completed_visits": visit_counts[AppointmentStatus.COMPLETED],
        "no_show_visits": visit_counts[AppointmentStatus.NO_SHOW],
        "cancelled_visits": visit_counts[AppointmentStatus.CANCELLED],
        "sample_tracking_recorded": tracking_count,
        "sample_receipt_recorded": receipt_count,
        "sample_rejected": rejected_count,
        "open_collections_queue": open_collections_queue_count(),
        "date_fields": {
            "home_collections": "created_at" if (params.get("date_field") or "").strip().lower() == "created" else "preferred_date",
            "lab_visits": "appointment_date",
        },
        "count_sources": {
            "home_collections": "LabCollectionRequest",
            "lab_visits": "LabVisitAppointment",
            "sample_tracking_recorded": "LabSampleTracking",
        },
        "unavailable": [
            "Sample barcode, lab receipt, and sample rejection stay Not recorded until LabSampleTracking rows exist.",
            "Confirmed home-collection slot stays Not recorded when confirmed_date or confirmed_slot is empty.",
        ],
    }


def open_collections_queue_count() -> int:
    open_home = LabCollectionRequest.objects.filter(
        is_deleted=False,
        collection_status__in=OPEN_COLLECTION_STATUSES,
    ).count()
    unfinished_visits = LabVisitAppointment.objects.filter(
        is_deleted=False,
        status__in=UNFINISHED_VISIT_STATUSES,
    ).count()
    return open_home + unfinished_visits


def get_collection(collection_id):
    try:
        return collection_queryset().get(pk=collection_id)
    except (LabCollectionRequest.DoesNotExist, ValueError, TypeError):
        return None


def get_visit(visit_id):
    try:
        return visit_queryset().get(pk=visit_id)
    except (LabVisitAppointment.DoesNotExist, ValueError, TypeError):
        return None


def _sample_rows_for_order(order: DiagnosticOrder) -> list[dict]:
    lines = DiagnosticOrderTestLine.objects.filter(order=order).select_related("service", "sample_tracking", "sample_tracking__received_by", "sample_tracking__received_by__user")
    executions = {
        item.test_line_id: item
        for item in LabOrderTestExecution.objects.filter(test_line__order=order)
    }
    rows = []
    for line in lines:
        tracking = getattr(line, "sample_tracking", None)
        execution = executions.get(line.id)
        rows.append(
            {
                "test_line_id": str(line.id),
                "test_name": line.service.name if line.service_id else None,
                "sample_tracking_recorded": tracking is not None,
                "sample_barcode": _recorded(tracking.sample_barcode if tracking else None),
                "sample_status": tracking.sample_status if tracking else NOT_RECORDED,
                "sample_collected_at": _recorded(_iso(tracking.collected_at) if tracking else None),
                "received_at_lab": _recorded(_iso(tracking.received_at_lab) if tracking else None),
                "received_by": _phlebotomist_name(tracking.received_by) if tracking and tracking.received_by_id else NOT_RECORDED,
                "rejected_reason": _recorded(tracking.rejected_reason if tracking else None),
                "execution_status": execution.execution_status if execution else NOT_RECORDED,
            }
        )
    return rows


def collection_detail_payload(collection: LabCollectionRequest) -> dict:
    payload = serialize_collection(collection)
    payload["samples"] = _sample_rows_for_order(collection.diagnostic_order)
    payload["collection_collected_at_label"] = "Home collection collected_at"
    return payload


def visit_detail_payload(visit: LabVisitAppointment) -> dict:
    payload = serialize_visit(visit)
    payload["samples"] = _sample_rows_for_order(visit.diagnostic_order)
    payload["visit_checked_in_at_label"] = "Lab visit checked_in_at"
    return payload


def sample_rows(params) -> list[dict]:
    orders = DiagnosticOrder.objects.filter(
        Q(collection_request__isnull=False) | Q(visit_appointment__isnull=False)
    ).select_related(
        "patient_profile",
        "patient_profile__account",
        "patient_profile__account__user",
        "collection_request",
        "visit_appointment",
        "lab_assignment",
        "lab_assignment__lab_branch",
        "lab_assignment__lab_branch__organization",
    )
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        orders = orders.filter(lab_assignment__lab_branch__organization_id=lab_id)
    search = (params.get("search") or "").strip()
    if search:
        orders = orders.filter(
            Q(order_number__icontains=search)
            | Q(patient_profile__first_name__icontains=search)
            | Q(patient_profile__last_name__icontains=search)
        )
    rows = []
    for order in orders:
        collection = getattr(order, "collection_request", None)
        visit = getattr(order, "visit_appointment", None)
        collected_label = None
        collected_at = None
        if collection is not None:
            collected_label = "Home collection collected_at"
            collected_at = collection.collected_at
        elif visit is not None:
            collected_label = "Lab visit checked_in_at"
            collected_at = visit.checked_in_at
        for sample in _sample_rows_for_order(order):
            rows.append(
                {
                    "order_id": str(order.id),
                    "order_number": order.order_number,
                    "order_href": f"/super-admin-dashboard/orders/{order.id}/",
                    "patient_name": _patient_name(order),
                    "patient_phone": _patient_phone(order),
                    "collection_or_check_in_label": collected_label,
                    "collection_or_check_in_at": _recorded(_iso(collected_at)),
                    **sample,
                }
            )
    return rows


def lab_rows(params) -> list[dict]:
    collections = list(filtered_collections(params))
    visits = list(filtered_visits(params))
    stats: dict[str, dict] = {}

    def bucket(org: LabOrganization) -> dict:
        key = str(org.id)
        if key not in stats:
            stats[key] = {
                "id": key,
                "name": org.display_name or org.organization_name,
                "home_collections": 0,
                "collected": 0,
                "failed_collections": 0,
                "lab_visits": 0,
                "checked_in_visits": 0,
                "completed_visits": 0,
                "no_show_visits": 0,
                "branches": {},
            }
        return stats[key]

    def branch_bucket(row, branch):
        key = str(branch.id)
        return row["branches"].setdefault(
            key,
            {
                "id": key,
                "name": branch.branch_name,
                "code": branch.branch_code,
                "home_collections": 0,
                "collected": 0,
                "failed_collections": 0,
                "lab_visits": 0,
                "checked_in_visits": 0,
                "completed_visits": 0,
                "no_show_visits": 0,
            },
        )

    for collection in collections:
        row = bucket(collection.lab_branch.organization)
        branch = branch_bucket(row, collection.lab_branch)
        row["home_collections"] += 1
        branch["home_collections"] += 1
        if collection.collection_status == CollectionStatus.COLLECTED:
            row["collected"] += 1
            branch["collected"] += 1
        if collection.collection_status == CollectionStatus.FAILED:
            row["failed_collections"] += 1
            branch["failed_collections"] += 1
    for visit in visits:
        row = bucket(visit.lab_branch.organization)
        branch = branch_bucket(row, visit.lab_branch)
        row["lab_visits"] += 1
        branch["lab_visits"] += 1
        if visit.status == AppointmentStatus.CHECKED_IN:
            row["checked_in_visits"] += 1
            branch["checked_in_visits"] += 1
        if visit.status == AppointmentStatus.COMPLETED:
            row["completed_visits"] += 1
            branch["completed_visits"] += 1
        if visit.status == AppointmentStatus.NO_SHOW:
            row["no_show_visits"] += 1
            branch["no_show_visits"] += 1
    rows = []
    for item in stats.values():
        item["branches"] = sorted(item["branches"].values(), key=lambda branch: branch["name"] or "")
        rows.append(item)
    rows.sort(key=lambda item: (-(item["home_collections"] + item["lab_visits"]), item["name"] or ""))
    return rows


def lab_detail_payload(lab_id, params) -> dict | None:
    try:
        lab = LabOrganization.objects.get(pk=lab_id)
    except (LabOrganization.DoesNotExist, ValueError, TypeError):
        return None
    rows = [row for row in lab_rows(params) if row["id"] == str(lab.id)]
    payload = rows[0] if rows else {
        "id": str(lab.id),
        "name": lab.display_name or lab.organization_name,
        "home_collections": 0,
        "collected": 0,
        "failed_collections": 0,
        "lab_visits": 0,
        "checked_in_visits": 0,
        "completed_visits": 0,
        "no_show_visits": 0,
        "branches": [],
    }
    merged = {**dict(params), "lab": str(lab.id)}
    payload["home"] = [serialize_collection(row) for row in filtered_collections(merged)]
    payload["visits"] = [serialize_visit(row) for row in filtered_visits(merged)]
    return payload


def _missing_updates():
    rows = []
    for collection in collection_queryset():
        missing = []
        if collection.collection_status == CollectionStatus.COLLECTED and collection.collected_at is None:
            missing.append("collected_at")
        if collection.collection_status == CollectionStatus.FAILED and collection.failed_at is None:
            missing.append("failed_at")
        if missing:
            item = serialize_collection(collection)
            item["missing_fields"] = missing
            rows.append(item)
    for visit in visit_queryset():
        missing = []
        if visit.status == AppointmentStatus.CHECKED_IN and visit.checked_in_at is None:
            missing.append("checked_in_at")
        if visit.status == AppointmentStatus.COMPLETED and visit.completed_at is None:
            missing.append("completed_at")
        if visit.status == AppointmentStatus.NO_SHOW and visit.no_show_at is None:
            missing.append("no_show_at")
        if missing:
            item = serialize_visit(visit)
            item["missing_fields"] = missing
            rows.append(item)
    accepted = LabOrderAssignment.objects.filter(
        status=LabAssignmentStatus.ACCEPTED,
        is_deleted=False,
    ).select_related("diagnostic_order", "lab_branch", "lab_branch__organization")
    for assignment in accepted:
        order = assignment.diagnostic_order
        mode = (order.sample_collection_mode or "").lower()
        if mode == "home" and not LabCollectionRequest.objects.filter(diagnostic_order=order, is_deleted=False).exists():
            rows.append(
                {
                    "order_id": str(order.id),
                    "order_number": order.order_number,
                    "order_href": f"/super-admin-dashboard/orders/{order.id}/",
                    "missing_fields": ["collection_request"],
                    "reason": "Accepted home assignment has no collection request.",
                }
            )
        if mode == "lab" and not LabVisitAppointment.objects.filter(diagnostic_order=order, is_deleted=False).exists():
            rows.append(
                {
                    "order_id": str(order.id),
                    "order_number": order.order_number,
                    "order_href": f"/super-admin-dashboard/orders/{order.id}/",
                    "missing_fields": ["visit_appointment"],
                    "reason": "Accepted lab visit assignment has no visit appointment.",
                }
            )
    return rows


def exceptions_payload(params) -> dict:
    today = timezone.localdate()
    collections = list(filtered_collections(params))
    visits = list(filtered_visits(params))
    queues = {
        "pending_collection": [serialize_collection(row) for row in collections if row.collection_status == CollectionStatus.PENDING],
        "failed_collection": [serialize_collection(row) for row in collections if row.collection_status == CollectionStatus.FAILED],
        "delayed_collection": [
            serialize_collection(row)
            for row in collections
            if row.preferred_date and row.preferred_date < today and row.collection_status in OPEN_COLLECTION_STATUSES
        ],
        "delayed_visit": [
            serialize_visit(row)
            for row in visits
            if row.appointment_date and row.appointment_date < today and row.status in DELAYED_VISIT_STATUSES
        ],
        "no_show": [serialize_visit(row) for row in visits if row.status == AppointmentStatus.NO_SHOW],
        "missing_updates": _missing_updates(),
        "sample_not_recorded": [],
    }
    for collection in collections:
        if collection.collection_status != CollectionStatus.COLLECTED:
            continue
        samples = _sample_rows_for_order(collection.diagnostic_order)
        if not samples or any(not item["sample_tracking_recorded"] for item in samples):
            item = serialize_collection(collection)
            item["reason"] = NOT_RECORDED
            queues["sample_not_recorded"].append(item)
    for visit in visits:
        if visit.status not in {AppointmentStatus.CHECKED_IN, AppointmentStatus.COMPLETED}:
            continue
        samples = _sample_rows_for_order(visit.diagnostic_order)
        if not samples or any(not item["sample_tracking_recorded"] for item in samples):
            item = serialize_visit(visit)
            item["reason"] = NOT_RECORDED
            queues["sample_not_recorded"].append(item)
    queue = (params.get("queue") or "").strip()
    payload = {"queues": {key: len(value) for key, value in queues.items()}}
    if queue:
        payload["queue"] = queue
        payload["results"] = queues.get(queue, [])
    else:
        payload["results"] = []
        payload.update(queues)
    return payload
