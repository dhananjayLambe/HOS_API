"""Read-only Super Admin lab performance aggregation.

Commercial totals reuse labs.api.services.lab_owner_metrics.evaluate.
Stage counts stay separate from billable business value.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from django.db.models import Prefetch, Q
from django.utils.dateparse import parse_date

from diagnostics_engine.choices.routing import DiagnosticOrderRoutingStatus
from diagnostics_engine.domain.reports.active_report import active_reports_queryset
from diagnostics_engine.models.choices import OrderLineType, OrderStatus, OrderTestLineStatus, ReportLifecycleStatus
from diagnostics_engine.models.orders import DiagnosticOrder, DiagnosticOrderItem, DiagnosticOrderTestLine
from labs.api.services.lab_owner_metrics import (
    ACCEPTED_ASSIGNMENT_STATUSES,
    COLLECTED_AMOUNT_NOTE,
    _item_billable,
    evaluate,
    money,
    money_text,
    month_window,
    parse_month,
)
from labs.choices.tracking import DeliveryStatus
from labs.choices.workflow import AppointmentStatus, CollectionStatus, LabAssignmentStatus, TestExecutionStatus
from labs.models import (
    LabBranch,
    LabCollectionRequest,
    LabOrderAssignment,
    LabOrderTestExecution,
    LabOrganization,
    LabReportDeliveryLog,
    LabVisitAppointment,
)

KOLKATA = ZoneInfo("Asia/Kolkata")
DEFAULT_PERIOD = "this_month"
NOT_RECORDED = "Not recorded"
WHATSAPP = "WHATSAPP"

METRIC_DEFINITIONS = {
    "platform_orders": (
        "Orders received from the platform count DiagnosticOrder rows. "
        "The date basis is order.created_at in Asia/Kolkata."
    ),
    "assignments": (
        "Assigned, accepted, rejected, and pending acceptance count LabOrderAssignment rows. "
        "The date basis is assigned_at in Asia/Kolkata."
    ),
    "collections": (
        "Home collections count LabCollectionRequest rows. Lab visits count LabVisitAppointment rows. "
        "Collection and visit statuses stay separate."
    ),
    "reports": (
        "Reports ready and delivered count active DiagnosticTestReport heads. "
        "Report lifecycle, report delivery_status, and LabReportDeliveryLog status stay separate."
    ),
    "whatsapp": (
        "WhatsApp report send counts LabReportDeliveryLog rows with delivery_channel=WHATSAPP. "
        "Sent, delivered, viewed, and failed stay separate."
    ),
    "business_value": (
        "Business value, lab payable, and platform earnings reuse Monthly Revenue evaluate(). "
        "A standalone item is billable when its active report is READY or DELIVERED. "
        "A package is billed once when every non-cancelled child line is billable. "
        "Rejected and cancelled work stays visible with zero earnings."
    ),
    "doctor_commission": (
        "Doctor commission sums doctor_earning_snapshot on the same billable items. "
        "It is not part of Monthly Revenue totals."
    ),
    "collected_amount": COLLECTED_AMOUNT_NOTE,
    "settlement": "Lab settlement paid is not recorded. Calculated lab payable is not a completed payout.",
}

COUNT_SOURCES = {
    "platform_orders": "DiagnosticOrder created_at",
    "assignments": "LabOrderAssignment assigned_at",
    "home_collections": "LabCollectionRequest created_at",
    "lab_visits": "LabVisitAppointment created_at",
    "test_lines": "DiagnosticOrderTestLine",
    "executions": "LabOrderTestExecution created_at",
    "reports": "active DiagnosticTestReport created_at",
    "whatsapp": "LabReportDeliveryLog WHATSAPP sent_at else created_at",
    "financials": "lab_owner_metrics.evaluate on LabOrderAssignment assigned_at",
}

DATE_FIELDS = {
    "platform_orders": "order.created_at",
    "assignments": "assigned_at",
    "financials": "assigned_at",
    "home_collections": "created_at",
    "lab_visits": "created_at",
    "executions": "created_at",
    "reports": "created_at",
    "whatsapp": "sent_at, else created_at",
}


def _as_params(params):
    if hasattr(params, "dict"):
        return params.dict()
    return dict(params or {})


def _kolkata_today():
    return datetime.now(KOLKATA).date()


def _day_bounds(day: date):
    start = datetime.combine(day, time.min, tzinfo=KOLKATA)
    return start, start + timedelta(days=1)


def period_window(params):
    params = _as_params(params)
    month_raw = (params.get("month") or "").strip()
    if month_raw:
        year, month_number = parse_month(month_raw)
        start, end = month_window(year, month_number)
        date_from = start.date()
        date_to = (end - timedelta(days=1)).date()
        return "month", date_from, date_to, start, end
    period = (params.get("period") or "").strip().lower() or DEFAULT_PERIOD
    today = _kolkata_today()
    if period == "today":
        start, end = _day_bounds(today)
        return period, today, today, start, end
    if period == "yesterday":
        day = today - timedelta(days=1)
        start, end = _day_bounds(day)
        return period, day, day, start, end
    if period in {"last_7_days", "last7"}:
        date_from = today - timedelta(days=6)
        start, _ = _day_bounds(date_from)
        _, end = _day_bounds(today)
        return "last_7_days", date_from, today, start, end
    if period in {"last_30_days", "last30"}:
        date_from = today - timedelta(days=29)
        start, _ = _day_bounds(date_from)
        _, end = _day_bounds(today)
        return "last_30_days", date_from, today, start, end
    if period in {"month", "this_month"}:
        date_from = today.replace(day=1)
        start, _ = _day_bounds(date_from)
        _, end = _day_bounds(today)
        return "this_month", date_from, today, start, end
    if period in {"last_month", "previous_month"}:
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        date_from = last_prev.replace(day=1)
        start, _ = _day_bounds(date_from)
        end, _ = _day_bounds(first_this)
        return "previous_month", date_from, last_prev, start, end
    if period == "custom":
        date_from = parse_date((params.get("date_from") or "").strip())
        date_to = parse_date((params.get("date_to") or "").strip())
        start = _day_bounds(date_from)[0] if date_from else None
        end = _day_bounds(date_to)[1] if date_to else None
        return period, date_from, date_to, start, end
    if period == "all":
        date_from = parse_date((params.get("date_from") or "").strip())
        date_to = parse_date((params.get("date_to") or "").strip())
        start = _day_bounds(date_from)[0] if date_from else None
        end = _day_bounds(date_to)[1] if date_to else None
        return period, date_from, date_to, start, end
    date_from = today.replace(day=1)
    start, _ = _day_bounds(date_from)
    _, end = _day_bounds(today)
    return DEFAULT_PERIOD, date_from, today, start, end


def _period_label(period, date_from, date_to):
    names = {
        "today": "Today",
        "yesterday": "Yesterday",
        "last_7_days": "Last 7 days",
        "last_30_days": "Last 30 days",
        "this_month": "This month",
        "previous_month": "Previous month",
        "custom": "Custom",
        "month": "Month",
        "all": "All dates",
    }
    name = names.get(period, period)
    if date_from and date_to:
        if date_from == date_to:
            return f"{name}: {date_from.isoformat()}"
        return f"{name}: {date_from.isoformat()} to {date_to.isoformat()}"
    return name


def period_payload(params):
    period, date_from, date_to, _, _ = period_window(params)
    return {
        "period": period,
        "date_from": date_from.isoformat() if date_from else None,
        "date_to": date_to.isoformat() if date_to else None,
        "timezone": "Asia/Kolkata",
        "label": _period_label(period, date_from, date_to),
    }


def paginate(rows: list, page: int, page_size: int) -> dict:
    total = len(rows)
    start = (page - 1) * page_size
    return {"count": total, "page": page, "page_size": page_size, "results": rows[start : start + page_size]}


def _uuid_param(params, *keys):
    params = _as_params(params)
    for key in keys:
        raw = (params.get(key) or "").strip()
        if raw:
            try:
                return UUID(raw)
            except ValueError:
                return None
    return None


def _filter_dt(qs, field, start, end):
    if start:
        qs = qs.filter(**{f"{field}__gte": start})
    if end:
        qs = qs.filter(**{f"{field}__lt": end})
    return qs


def _lab_id(params):
    return _uuid_param(params, "lab_id", "lab")


def _branch_id(params):
    return _uuid_param(params, "branch_id", "branch")


def _item_prefetch():
    return DiagnosticOrderItem.objects.filter(deleted_at__isnull=True).prefetch_related(
        Prefetch("test_lines", queryset=DiagnosticOrderTestLine.objects.all())
    )


def assignment_queryset(params):
    params = _as_params(params)
    _, _, _, start, end = period_window(params)
    qs = (
        LabOrderAssignment.objects.filter(is_deleted=False)
        .select_related("diagnostic_order", "lab_branch", "lab_branch__organization")
        .prefetch_related(Prefetch("diagnostic_order__items", queryset=_item_prefetch()))
        .order_by("-assigned_at")
    )
    qs = _filter_dt(qs, "assigned_at", start, end)
    lab_id = _lab_id(params)
    branch_id = _branch_id(params)
    if lab_id:
        qs = qs.filter(lab_branch__organization_id=lab_id)
    if branch_id:
        qs = qs.filter(lab_branch_id=branch_id)
    assignment_status = (params.get("assignment_status") or "").strip()
    if assignment_status:
        qs = qs.filter(status=assignment_status)
    order_status = (params.get("order_status") or "").strip()
    if order_status:
        qs = qs.filter(diagnostic_order__status=order_status)
    source = (params.get("order_source") or params.get("source") or "").strip()
    if source:
        qs = qs.filter(diagnostic_order__source=source)
    collection_mode = (params.get("collection_mode") or "").strip()
    if collection_mode:
        qs = qs.filter(diagnostic_order__sample_collection_mode=collection_mode)
    return qs


def platform_orders(params):
    params = _as_params(params)
    _, _, _, start, end = period_window(params)
    qs = DiagnosticOrder.objects.all()
    qs = _filter_dt(qs, "created_at", start, end)
    lab_id = _lab_id(params)
    branch_id = _branch_id(params)
    if lab_id:
        qs = qs.filter(lab_assignment__lab_branch__organization_id=lab_id, lab_assignment__is_deleted=False)
    if branch_id:
        qs = qs.filter(lab_assignment__lab_branch_id=branch_id, lab_assignment__is_deleted=False)
    source = (params.get("order_source") or params.get("source") or "").strip()
    if source:
        qs = qs.filter(source=source)
    collection_mode = (params.get("collection_mode") or "").strip()
    if collection_mode:
        qs = qs.filter(sample_collection_mode=collection_mode)
    order_status = (params.get("order_status") or "").strip()
    if order_status:
        qs = qs.filter(status=order_status)
    return qs


def _assignment_flags(assignment):
    order = assignment.diagnostic_order
    rejected = assignment.status == LabAssignmentStatus.REJECTED
    cancelled = assignment.status == LabAssignmentStatus.CANCELLED or order.status == OrderStatus.CANCELLED
    accepted = (
        not rejected
        and not cancelled
        and (assignment.accepted_at is not None or assignment.status in ACCEPTED_ASSIGNMENT_STATUSES)
    )
    return rejected, cancelled, accepted


def _billable_item(assignment, item):
    rejected, cancelled, _ = _assignment_flags(assignment)
    billable, line_count = _item_billable(item)
    if rejected or cancelled:
        return False, 0
    return billable, line_count


def commercial_payload(assignments):
    metrics = evaluate(assignments)
    doctor = Decimal("0.00")
    billable_items = 0
    billable_orders = 0
    pending_pricing = 0
    split_mismatch = 0
    missing_snapshots = 0
    for assignment in assignments:
        order_billable = False
        for item in assignment.diagnostic_order.items.all():
            pending = bool((item.metadata_snapshot or {}).get("pricing_pending_branch"))
            if pending or item.price_snapshot == 0:
                pending_pricing += 1
                missing_snapshots += 1
            split = money(item.lab_payout_snapshot) + money(item.platform_earning_snapshot) + money(item.doctor_earning_snapshot)
            if money(item.price_snapshot) != split:
                split_mismatch += 1
            billable, _ = _billable_item(assignment, item)
            if billable:
                doctor += money(item.doctor_earning_snapshot)
                billable_items += 1
                order_billable = True
        if order_billable:
            billable_orders += 1
    earnings_per_order = money(metrics["platform_fee"] / billable_orders) if billable_orders else Decimal("0.00")
    return {
        "orders_received": metrics["orders_received"],
        "orders_accepted": metrics["orders_accepted"],
        "orders_rejected": metrics["orders_rejected"],
        "orders_cancelled": metrics["orders_cancelled"],
        "orders_completed": metrics["orders_completed"],
        "orders_partially_completed": metrics["orders_partially_completed"],
        "tests_booked": metrics["tests_booked"],
        "tests_completed": metrics["tests_completed"],
        "tests_cancelled": metrics["tests_cancelled"],
        "tests_rejected": metrics["tests_rejected"],
        "billable_items": billable_items,
        "billable_orders": billable_orders,
        "business_value": money_text(metrics["business_value"]),
        "lab_payable": money_text(metrics["lab_payout"]),
        "platform_earnings": money_text(metrics["platform_fee"]),
        "doctor_commission": money_text(doctor),
        "platform_earnings_per_billable_order": money_text(earnings_per_order),
        "pending_pricing_items": pending_pricing,
        "split_mismatch_items": split_mismatch,
        "missing_snapshot_items": missing_snapshots,
        "collected_amount": None,
        "collected_amount_note": COLLECTED_AMOUNT_NOTE,
        "settlement_paid": None,
        "settlement_paid_note": "Lab settlement paid is not recorded.",
    }


def stage_payload(params):
    params = _as_params(params)
    _, _, _, start, end = period_window(params)
    orders = platform_orders(params)
    assignments = assignment_queryset(params)
    lab_id = _lab_id(params)
    branch_id = _branch_id(params)

    collections = LabCollectionRequest.objects.filter(is_deleted=False)
    visits = LabVisitAppointment.objects.filter(is_deleted=False)
    executions = LabOrderTestExecution.objects.filter(is_deleted=False)
    collections = _filter_dt(collections, "created_at", start, end)
    visits = _filter_dt(visits, "created_at", start, end)
    executions = _filter_dt(executions, "created_at", start, end)
    if lab_id:
        collections = collections.filter(lab_branch__organization_id=lab_id)
        visits = visits.filter(lab_branch__organization_id=lab_id)
        executions = executions.filter(lab_branch__organization_id=lab_id)
    if branch_id:
        collections = collections.filter(lab_branch_id=branch_id)
        visits = visits.filter(lab_branch_id=branch_id)
        executions = executions.filter(lab_branch_id=branch_id)

    reports = active_reports_queryset()
    reports = _filter_dt(reports, "created_at", start, end)
    if lab_id or branch_id:
        order_ids = assignments.values("diagnostic_order_id")
        reports = reports.filter(order_test_line__order_id__in=order_ids)
    report_status = (params.get("report_status") or "").strip()
    if report_status:
        reports = reports.filter(status=report_status)
    delivery_status = (params.get("delivery_status") or "").strip()
    if delivery_status:
        reports = reports.filter(delivery_status=delivery_status)

    logs = LabReportDeliveryLog.objects.filter(is_deleted=False, delivery_channel__iexact=WHATSAPP)
    if start:
        logs = logs.filter(Q(sent_at__gte=start) | Q(sent_at__isnull=True, created_at__gte=start))
    if end:
        logs = logs.filter(Q(sent_at__lt=end) | Q(sent_at__isnull=True, created_at__lt=end))
    if lab_id or branch_id:
        logs = logs.filter(diagnostic_test_report__order_test_line__order_id__in=assignments.values("diagnostic_order_id"))

    test_lines = DiagnosticOrderTestLine.objects.filter(order_id__in=orders.values("id"))
    assignment_rows = list(assignments)
    pending_acceptance = sum(1 for row in assignment_rows if row.status == LabAssignmentStatus.PENDING)
    accepted = 0
    rejected = 0
    in_progress = 0
    for row in assignment_rows:
        is_rejected, is_cancelled, is_accepted = _assignment_flags(row)
        if is_rejected:
            rejected += 1
        if is_accepted:
            accepted += 1
        if is_accepted and row.diagnostic_order.status not in {
            OrderStatus.COMPLETED,
            OrderStatus.PARTIAL,
            OrderStatus.CANCELLED,
        }:
            in_progress += 1

    return {
        "platform_orders": orders.count(),
        "awaiting_assignment": orders.filter(routing_status=DiagnosticOrderRoutingStatus.AWAITING_ASSIGNMENT).count(),
        "no_match": orders.filter(routing_status=DiagnosticOrderRoutingStatus.NO_MATCH_FOUND).count(),
        "assigned": len(assignment_rows),
        "pending_acceptance": pending_acceptance,
        "accepted": accepted,
        "rejected": rejected,
        "in_progress": in_progress,
        "home_collections": collections.count(),
        "home_collected": collections.filter(collection_status=CollectionStatus.COLLECTED).count(),
        "home_pending": collections.filter(
            collection_status__in={CollectionStatus.PENDING, CollectionStatus.ASSIGNED, CollectionStatus.IN_PROGRESS}
        ).count(),
        "lab_visits": visits.count(),
        "visits_checked_in": visits.filter(status=AppointmentStatus.CHECKED_IN).count(),
        "visits_completed": visits.filter(status=AppointmentStatus.COMPLETED).count(),
        "visits_no_show": visits.filter(status=AppointmentStatus.NO_SHOW).count(),
        "test_lines": test_lines.count(),
        "test_lines_pending": test_lines.filter(status=OrderTestLineStatus.PENDING).count(),
        "test_lines_completed": test_lines.filter(status=OrderTestLineStatus.COMPLETED).count(),
        "test_lines_cancelled": test_lines.filter(status=OrderTestLineStatus.CANCELLED).count(),
        "executions": executions.count(),
        "executions_pending": executions.filter(execution_status=TestExecutionStatus.PENDING).count(),
        "reports_ready": reports.filter(status=ReportLifecycleStatus.READY).count(),
        "reports_delivered": reports.filter(status=ReportLifecycleStatus.DELIVERED).count(),
        "reports_pending": reports.filter(status=ReportLifecycleStatus.PENDING).count(),
        "reports_in_progress": reports.filter(status=ReportLifecycleStatus.IN_PROGRESS).count(),
        "reports_rejected": reports.filter(status=ReportLifecycleStatus.REJECTED).count(),
        "report_delivery_pending": reports.filter(delivery_status=DeliveryStatus.PENDING).count(),
        "whatsapp_logs": logs.count(),
        "whatsapp_sent": logs.filter(delivery_status=DeliveryStatus.SENT).count(),
        "whatsapp_delivered": logs.filter(delivery_status=DeliveryStatus.DELIVERED).count(),
        "whatsapp_viewed": logs.filter(delivery_status=DeliveryStatus.VIEWED).count(),
        "whatsapp_failed": logs.filter(delivery_status=DeliveryStatus.FAILED).count(),
        "orders_completed": orders.filter(status=OrderStatus.COMPLETED).count(),
        "orders_partial": orders.filter(status=OrderStatus.PARTIAL).count(),
        "orders_cancelled": orders.filter(status=OrderStatus.CANCELLED).count(),
        "unassigned_orders": orders.filter(lab_assignment__isnull=True).count()
        if not lab_id and not branch_id
        else 0,
    }


def _base_payload(params):
    return {
        "period": period_payload(params),
        "date_fields": DATE_FIELDS,
        "count_sources": COUNT_SOURCES,
        "metric_definitions": METRIC_DEFINITIONS,
        "collected_amount": None,
        "collected_amount_note": COLLECTED_AMOUNT_NOTE,
        "settlement_paid": None,
        "settlement_paid_note": "Lab settlement paid is not recorded.",
    }


def overview_payload(params):
    assignments = list(assignment_queryset(params))
    stages = stage_payload(params)
    financials = commercial_payload(assignments)
    payload = _base_payload(params)
    payload.update(
        {
            "stages": stages,
            "kpis": {
                "platform_orders": stages["platform_orders"],
                "assigned": stages["assigned"],
                "accepted": financials["orders_accepted"],
                "rejected": financials["orders_rejected"],
                "completed": stages["orders_completed"],
                "reports_ready": stages["reports_ready"],
                "whatsapp_sent": stages["whatsapp_sent"] + stages["whatsapp_delivered"] + stages["whatsapp_viewed"],
                "business_value": financials["business_value"],
                "lab_payable": financials["lab_payable"],
                "platform_earnings": financials["platform_earnings"],
                "doctor_commission": financials["doctor_commission"],
                "missing_snapshot_items": financials["missing_snapshot_items"],
            },
            "financials": financials,
        }
    )
    return payload


def trends_payload(params):
    params = _as_params(params)
    _, date_from, date_to, start, end = period_window(params)
    if date_from is None or date_to is None:
        first_assignment = LabOrderAssignment.objects.filter(is_deleted=False).order_by("assigned_at").first()
        first_order = DiagnosticOrder.objects.order_by("created_at").first()
        candidates = []
        if first_assignment:
            candidates.append(first_assignment.assigned_at.astimezone(KOLKATA).date())
        if first_order:
            candidates.append(first_order.created_at.astimezone(KOLKATA).date())
        date_from = min(candidates) if candidates else _kolkata_today()
        date_to = _kolkata_today()
    results = []
    day = date_from
    while day <= date_to:
        day_params = {**params, "period": "custom", "date_from": day.isoformat(), "date_to": day.isoformat()}
        assignments = list(assignment_queryset(day_params))
        financials = commercial_payload(assignments)
        stages = stage_payload(day_params)
        results.append(
            {
                "date": day.isoformat(),
                "platform_orders": stages["platform_orders"],
                "assigned": stages["assigned"],
                "accepted": financials["orders_accepted"],
                "rejected": financials["orders_rejected"],
                "reports_ready": stages["reports_ready"],
                "whatsapp_logs": stages["whatsapp_logs"],
                "business_value": financials["business_value"],
                "platform_earnings": financials["platform_earnings"],
                "lab_payable": financials["lab_payable"],
            }
        )
        day += timedelta(days=1)
    payload = _base_payload(params)
    payload["results"] = results
    payload["trend_date_basis"] = {
        "platform_orders": "order.created_at",
        "assigned": "assigned_at",
        "financials": "assigned_at",
        "reports_ready": "report.created_at",
        "whatsapp_logs": "sent_at, else created_at",
    }
    return payload


def _rate(numerator, denominator):
    if not denominator:
        return None
    return round((numerator / denominator) * 100, 1)


def _org_name(org):
    return org.display_name or org.organization_name


def lab_rows(params):
    params = _as_params(params)
    assignments = list(assignment_queryset({**params, "lab_id": "", "branch_id": ""}))
    grouped: dict[str, dict] = {}
    for assignment in assignments:
        org = assignment.lab_branch.organization
        key = str(org.id)
        row = grouped.setdefault(
            key,
            {
                "id": key,
                "name": _org_name(org),
                "assignments": [],
                "href": f"/super-admin-dashboard/lab-performance/{org.id}/",
            },
        )
        row["assignments"].append(assignment)
    lab_id = _lab_id(params)
    rows = []
    for key, row in grouped.items():
        if lab_id and key != str(lab_id):
            continue
        financials = commercial_payload(row["assignments"])
        assigned = len(row["assignments"])
        rows.append(
            {
                "id": row["id"],
                "name": row["name"],
                "assigned": assigned,
                "accepted": financials["orders_accepted"],
                "rejected": financials["orders_rejected"],
                "completed": financials["orders_completed"],
                "partial": financials["orders_partially_completed"],
                "acceptance_rate": _rate(financials["orders_accepted"], assigned),
                "rejection_rate": _rate(financials["orders_rejected"], assigned),
                "completion_rate": _rate(financials["orders_completed"], assigned),
                "business_value": financials["business_value"],
                "lab_payable": financials["lab_payable"],
                "platform_earnings": financials["platform_earnings"],
                "doctor_commission": financials["doctor_commission"],
                "missing_snapshot_items": financials["missing_snapshot_items"],
                "href": row["href"],
            }
        )
    rows.sort(key=lambda item: (-item["assigned"], item["name"]))
    return rows


def labs_payload(params, page, page_size):
    payload = paginate(lab_rows(params), page, page_size)
    payload["period"] = period_payload(params)
    return payload


def branch_rows(params):
    params = _as_params(params)
    assignments = list(assignment_queryset({**params, "branch_id": ""}))
    grouped: dict[str, dict] = {}
    for assignment in assignments:
        branch = assignment.lab_branch
        key = str(branch.id)
        row = grouped.setdefault(
            key,
            {
                "id": key,
                "name": branch.branch_name,
                "lab_id": str(branch.organization_id),
                "lab_name": _org_name(branch.organization),
                "assignments": [],
                "href": f"/super-admin-dashboard/lab-performance/branches/{branch.id}/",
            },
        )
        row["assignments"].append(assignment)
    branch_id = _branch_id(params)
    rows = []
    for key, row in grouped.items():
        if branch_id and key != str(branch_id):
            continue
        financials = commercial_payload(row["assignments"])
        assigned = len(row["assignments"])
        rows.append(
            {
                "id": row["id"],
                "name": row["name"],
                "lab_id": row["lab_id"],
                "lab_name": row["lab_name"],
                "assigned": assigned,
                "accepted": financials["orders_accepted"],
                "rejected": financials["orders_rejected"],
                "completed": financials["orders_completed"],
                "partial": financials["orders_partially_completed"],
                "acceptance_rate": _rate(financials["orders_accepted"], assigned),
                "rejection_rate": _rate(financials["orders_rejected"], assigned),
                "completion_rate": _rate(financials["orders_completed"], assigned),
                "business_value": financials["business_value"],
                "lab_payable": financials["lab_payable"],
                "platform_earnings": financials["platform_earnings"],
                "doctor_commission": financials["doctor_commission"],
                "missing_snapshot_items": financials["missing_snapshot_items"],
                "href": row["href"],
            }
        )
    rows.sort(key=lambda item: (-item["assigned"], item["name"]))
    return rows


def branches_payload(params, page, page_size):
    payload = paginate(branch_rows(params), page, page_size)
    payload["period"] = period_payload(params)
    return payload


def get_lab(lab_id):
    return LabOrganization.objects.filter(pk=lab_id, is_deleted=False).first()


def get_branch(branch_id):
    return LabBranch.objects.filter(pk=branch_id, is_deleted=False).select_related("organization").first()


def lab_detail_payload(lab, params):
    scoped = {**_as_params(params), "lab_id": str(lab.id)}
    payload = overview_payload(scoped)
    payload["lab"] = {"id": str(lab.id), "name": _org_name(lab)}
    payload["branches"] = branch_rows(scoped)
    payload["trends"] = trends_payload(scoped)["results"]
    return payload


def branch_detail_payload(branch, params):
    scoped = {**_as_params(params), "branch_id": str(branch.id), "lab_id": str(branch.organization_id)}
    payload = overview_payload(scoped)
    payload["branch"] = {
        "id": str(branch.id),
        "name": branch.branch_name,
        "lab_id": str(branch.organization_id),
        "lab_name": _org_name(branch.organization),
    }
    payload["trends"] = trends_payload(scoped)["results"]
    return payload


def order_rows(params):
    rows = []
    for assignment in assignment_queryset(params):
        order = assignment.diagnostic_order
        financials = commercial_payload([assignment])
        rows.append(
            {
                "assignment_id": str(assignment.id),
                "order_id": str(order.id),
                "order_number": order.order_number,
                "lab_name": _org_name(assignment.lab_branch.organization),
                "branch_name": assignment.lab_branch.branch_name,
                "assignment_status": assignment.status,
                "order_status": order.status,
                "routing_status": order.routing_status,
                "source": order.source,
                "collection_mode": order.sample_collection_mode,
                "assigned_at": assignment.assigned_at.astimezone(KOLKATA).isoformat(),
                "business_value": financials["business_value"],
                "lab_payable": financials["lab_payable"],
                "platform_earnings": financials["platform_earnings"],
                "doctor_commission": financials["doctor_commission"],
            }
        )
    return rows


def orders_payload(params, page, page_size):
    payload = paginate(order_rows(params), page, page_size)
    payload["period"] = period_payload(params)
    payload["date_fields"] = DATE_FIELDS
    return payload


def financials_payload(params):
    assignments = list(assignment_queryset(params))
    payload = _base_payload(params)
    payload["financials"] = commercial_payload(assignments)
    payload["labs"] = lab_rows(params)
    payload["branches"] = branch_rows(params)
    tests = {}
    packages = {}
    for assignment in assignments:
        for item in assignment.diagnostic_order.items.all():
            billable, _ = _billable_item(assignment, item)
            bucket = packages if item.line_type == OrderLineType.PACKAGE else tests
            row = bucket.setdefault(
                item.name_snapshot,
                {"name": item.name_snapshot, "booked": 0, "billable": 0, "business_value": Decimal("0.00")},
            )
            row["booked"] += 1
            if billable:
                row["billable"] += 1
                row["business_value"] += money(item.price_snapshot)
    payload["tests"] = [
        {**row, "business_value": money_text(row["business_value"])} for row in sorted(tests.values(), key=lambda item: item["name"])
    ]
    payload["packages"] = [
        {**row, "business_value": money_text(row["business_value"])}
        for row in sorted(packages.values(), key=lambda item: item["name"])
    ]
    return payload


def exception_rows(params):
    params = _as_params(params)
    rows = []
    assignments = list(assignment_queryset(params))
    for assignment in assignments:
        rejected, cancelled, _ = _assignment_flags(assignment)
        for item in assignment.diagnostic_order.items.all():
            pending = bool((item.metadata_snapshot or {}).get("pricing_pending_branch"))
            if pending or item.price_snapshot == 0:
                rows.append(
                    {
                        "type": "missing_financial_snapshot",
                        "order_number": assignment.diagnostic_order.order_number,
                        "item": item.name_snapshot,
                        "detail": "Pending branch pricing or zero selling snapshot",
                    }
                )
            split = money(item.lab_payout_snapshot) + money(item.platform_earning_snapshot) + money(item.doctor_earning_snapshot)
            if money(item.price_snapshot) != split:
                rows.append(
                    {
                        "type": "financial_split_mismatch",
                        "order_number": assignment.diagnostic_order.order_number,
                        "item": item.name_snapshot,
                        "detail": "Selling snapshot does not equal lab payout plus platform earning plus doctor commission",
                    }
                )
            if (rejected or cancelled) and (
                money(item.price_snapshot) or money(item.lab_payout_snapshot) or money(item.platform_earning_snapshot)
            ):
                rows.append(
                    {
                        "type": "rejected_or_cancelled_nonzero_snapshots",
                        "order_number": assignment.diagnostic_order.order_number,
                        "item": item.name_snapshot,
                        "detail": "Rejected or cancelled work keeps stored snapshots; calculated earnings stay zero",
                    }
                )
            if item.line_type == OrderLineType.PACKAGE:
                billable, line_count = _item_billable(item)
                active = [line for line in item.test_lines.all() if line.status != OrderTestLineStatus.CANCELLED]
                if active and line_count < len(active):
                    rows.append(
                        {
                            "type": "incomplete_package_reports",
                            "order_number": assignment.diagnostic_order.order_number,
                            "item": item.name_snapshot,
                            "detail": "Package is not billable until every non-cancelled child line has a ready or delivered report",
                        }
                    )
        if assignment.lab_branch_id is None:
            rows.append(
                {
                    "type": "missing_lab_branch",
                    "order_number": assignment.diagnostic_order.order_number,
                    "item": "",
                    "detail": "Assignment has no lab branch",
                }
            )
    _, _, _, start, end = period_window(params)
    unassigned = platform_orders({**params, "lab_id": "", "branch_id": ""}).filter(lab_assignment__isnull=True)
    for order in unassigned:
        rows.append(
            {
                "type": "unassigned_platform_order",
                "order_number": order.order_number,
                "item": "",
                "detail": "Platform order has no LabOrderAssignment",
            }
        )
    failed_logs = LabReportDeliveryLog.objects.filter(is_deleted=False, delivery_status=DeliveryStatus.FAILED)
    if start:
        failed_logs = failed_logs.filter(Q(sent_at__gte=start) | Q(sent_at__isnull=True, created_at__gte=start))
    if end:
        failed_logs = failed_logs.filter(Q(sent_at__lt=end) | Q(sent_at__isnull=True, created_at__lt=end))
    for log in failed_logs.select_related("diagnostic_test_report__order_test_line__order"):
        rows.append(
            {
                "type": "report_delivery_failed",
                "order_number": log.diagnostic_test_report.order_test_line.order.order_number,
                "item": "",
                "detail": "Report delivery log status is FAILED",
            }
        )
    financial_status = (params.get("financial_status") or "").strip()
    if financial_status == "missing":
        rows = [row for row in rows if row["type"] in {"missing_financial_snapshot", "financial_split_mismatch"}]
    return rows


def exceptions_payload(params, page, page_size):
    payload = paginate(exception_rows(params), page, page_size)
    payload["period"] = period_payload(params)
    return payload


def filters_payload():
    labs = [
        {"id": str(org.id), "name": _org_name(org)}
        for org in LabOrganization.objects.filter(is_deleted=False).order_by("display_name", "organization_name")
    ]
    branches = [
        {
            "id": str(branch.id),
            "name": branch.branch_name,
            "lab_id": str(branch.organization_id),
        }
        for branch in LabBranch.objects.filter(is_deleted=False).select_related("organization").order_by("branch_name")
    ]
    return {
        "labs": labs,
        "branches": branches,
        "periods": [
            "today",
            "yesterday",
            "last_7_days",
            "last_30_days",
            "this_month",
            "previous_month",
            "custom",
            "all",
        ],
        "default_period": DEFAULT_PERIOD,
        "order_statuses": [choice[0] for choice in OrderStatus.choices],
        "assignment_statuses": [choice[0] for choice in LabAssignmentStatus.choices],
        "report_statuses": [choice[0] for choice in ReportLifecycleStatus.choices],
        "delivery_statuses": [choice[0] for choice in DeliveryStatus.choices],
        "collection_modes": ["home", "lab"],
        "order_sources": ["emr", "app", "admin", "api"],
        "financial_statuses": ["billable", "non_billable", "missing"],
    }
