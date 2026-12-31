"""Super Admin read-only test execution and report monitoring."""

from __future__ import annotations

from datetime import datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from diagnostics_engine.domain.reports.active_report import (
    active_reports_queryset,
    get_active_report_for_line,
    get_primary_artifact,
)
from diagnostics_engine.models.choices import ReportLifecycleStatus
from diagnostics_engine.models.reports import DiagnosticTestReport
from labs.choices.tracking import DeliveryStatus
from labs.choices.workflow import TestExecutionStatus
from labs.models.lab_tracking import LabReportDeliveryLog
from labs.models.lab_workflow import LabOrderTestExecution

NOT_RECORDED = "Not recorded"
IN_PROGRESS_EXECUTION_STATUSES = {
    TestExecutionStatus.ACCEPTED,
    TestExecutionStatus.SCHEDULED,
    TestExecutionStatus.SAMPLE_COLLECTED,
    TestExecutionStatus.IN_PROCESSING,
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
        return parse_date((params.get("date_from") or "").strip()), parse_date((params.get("date_to") or "").strip())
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


def _day_bounds(day):
    start = timezone.make_aware(datetime.combine(day, time.min), _tz())
    end = start + timedelta(days=1)
    return start, end


def _apply_created(qs, params):
    date_from, date_to = period_dates(params)
    if date_from:
        qs = qs.filter(created_at__gte=_day_bounds(date_from)[0])
    if date_to:
        qs = qs.filter(created_at__lt=_day_bounds(date_to)[1])
    return qs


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


def _lab_from_branch(branch):
    if branch is None:
        return None, None, None, None
    org = branch.organization
    return str(org.id), org.display_name or org.organization_name, str(branch.id), branch.branch_name


def _order_href(order):
    return f"/super-admin-dashboard/orders/{order.id}/" if order else None


def execution_queryset():
    return LabOrderTestExecution.objects.filter(is_deleted=False).select_related(
        "lab_branch",
        "lab_branch__organization",
        "assignment",
        "test_line",
        "test_line__service",
        "test_line__order",
        "test_line__order__patient_profile",
        "test_line__order__patient_profile__account",
        "test_line__order__patient_profile__account__user",
        "test_line__order__lab_assignment",
    )


def filtered_executions(params):
    qs = _apply_created(execution_queryset(), params)
    status_filter = (params.get("status") or "").strip().lower()
    if status_filter:
        qs = qs.filter(execution_status=status_filter)
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        qs = qs.filter(lab_branch__organization_id=lab_id)
    branch_id = (params.get("branch") or params.get("branch_id") or "").strip()
    if branch_id:
        qs = qs.filter(lab_branch_id=branch_id)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(test_line__order__order_number__icontains=search)
            | Q(test_line__service__name__icontains=search)
            | Q(test_line__order__patient_profile__first_name__icontains=search)
            | Q(test_line__order__patient_profile__last_name__icontains=search)
            | Q(lab_branch__branch_name__icontains=search)
            | Q(lab_branch__organization__organization_name__icontains=search)
        )
    return qs.order_by("-created_at")


def report_queryset():
    return active_reports_queryset().select_related(
        "order_test_line",
        "order_test_line__service",
        "order_test_line__order",
        "order_test_line__order__patient_profile",
        "order_test_line__order__patient_profile__account",
        "order_test_line__order__patient_profile__account__user",
        "order_test_line__order__lab_assignment",
        "order_test_line__order__lab_assignment__lab_branch",
        "order_test_line__order__lab_assignment__lab_branch__organization",
        "supersedes",
    )


def filtered_reports(params):
    qs = _apply_created(report_queryset(), params)
    status_filter = (params.get("status") or "").strip().lower()
    if status_filter:
        qs = qs.filter(status=status_filter)
    delivery_filter = (params.get("delivery_status") or "").strip().upper()
    if delivery_filter:
        qs = qs.filter(delivery_status=delivery_filter)
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        qs = qs.filter(order_test_line__order__lab_assignment__lab_branch__organization_id=lab_id)
    branch_id = (params.get("branch") or params.get("branch_id") or "").strip()
    if branch_id:
        qs = qs.filter(order_test_line__order__lab_assignment__lab_branch_id=branch_id)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(order_test_line__order__order_number__icontains=search)
            | Q(report_number__icontains=search)
            | Q(order_test_line__service__name__icontains=search)
            | Q(order_test_line__order__patient_profile__first_name__icontains=search)
            | Q(order_test_line__order__patient_profile__last_name__icontains=search)
        )
    return qs.order_by("-created_at")


def delivery_queryset():
    return LabReportDeliveryLog.objects.filter(is_deleted=False).select_related(
        "diagnostic_test_report",
        "diagnostic_test_report__order_test_line",
        "diagnostic_test_report__order_test_line__service",
        "diagnostic_test_report__order_test_line__order",
        "diagnostic_test_report__order_test_line__order__patient_profile",
        "diagnostic_test_report__order_test_line__order__patient_profile__account",
        "diagnostic_test_report__order_test_line__order__patient_profile__account__user",
        "diagnostic_test_report__order_test_line__order__lab_assignment",
        "diagnostic_test_report__order_test_line__order__lab_assignment__lab_branch",
        "diagnostic_test_report__order_test_line__order__lab_assignment__lab_branch__organization",
    )


def filtered_deliveries(params):
    qs = _apply_created(delivery_queryset(), params)
    status_filter = (params.get("status") or params.get("delivery_status") or "").strip().upper()
    if status_filter:
        qs = qs.filter(delivery_status=status_filter)
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        qs = qs.filter(diagnostic_test_report__order_test_line__order__lab_assignment__lab_branch__organization_id=lab_id)
    branch_id = (params.get("branch") or params.get("branch_id") or "").strip()
    if branch_id:
        qs = qs.filter(diagnostic_test_report__order_test_line__order__lab_assignment__lab_branch_id=branch_id)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(diagnostic_test_report__order_test_line__order__order_number__icontains=search)
            | Q(diagnostic_test_report__order_test_line__service__name__icontains=search)
            | Q(delivery_channel__icontains=search)
        )
    return qs.order_by("-created_at")


def _usable_primary(report: DiagnosticTestReport):
    artifact = get_primary_artifact(report)
    if artifact is None:
        return None
    has_file = bool(artifact.storage_key or (artifact.file and artifact.file.name))
    if not has_file:
        return None
    return artifact


def serialize_execution(execution: LabOrderTestExecution) -> dict:
    line = execution.test_line
    order = line.order if line else None
    report = get_active_report_for_line(line) if line else None
    lab_id, lab_name, branch_id, branch_name = _lab_from_branch(execution.lab_branch)
    meta = execution.metadata or {}
    return {
        "id": str(execution.id),
        "order_id": str(order.id) if order else None,
        "order_number": order.order_number if order else None,
        "order_href": _order_href(order),
        "test_line_id": str(line.id) if line else None,
        "test_name": line.service.name if line and line.service_id else None,
        "patient_name": _patient_name(order),
        "patient_phone": _patient_phone(order),
        "lab_id": lab_id,
        "lab_name": lab_name,
        "branch_id": branch_id,
        "branch_name": branch_name,
        "execution_status": execution.execution_status,
        "execution_type": execution.execution_type,
        "assignment_status": execution.assignment.status if execution.assignment_id else None,
        "created_at": _iso(execution.created_at),
        "updated_at": _iso(execution.updated_at),
        "accepted_at": _recorded(_iso(execution.accepted_at)),
        "started_at": _recorded(_iso(execution.started_at)),
        "sample_collected_at": _recorded(_iso(execution.sample_collected_at)),
        "processing_started_at": _recorded(_iso(execution.processing_started_at)),
        "report_ready_at": _recorded(_iso(execution.report_ready_at)),
        "completed_at": _recorded(_iso(execution.completed_at)),
        "failed_at": _recorded(_iso(execution.failed_at)),
        "cancelled_at": _recorded(_iso(execution.cancelled_at)),
        "execution_source": _recorded(meta.get("execution_source")),
        "provisioned_at": _recorded(meta.get("provisioned_at")),
        "report_id": str(report.id) if report else None,
        "report_status": report.status if report else NOT_RECORDED,
        "report_delivery_status": report.delivery_status if report else NOT_RECORDED,
        "report_href": f"/super-admin-dashboard/reports/{report.id}/" if report else None,
    }


def serialize_report(report: DiagnosticTestReport) -> dict:
    line = report.order_test_line
    order = line.order if line else None
    assignment = getattr(order, "lab_assignment", None) if order else None
    branch = assignment.lab_branch if assignment else None
    lab_id, lab_name, branch_id, branch_name = _lab_from_branch(branch)
    artifact = _usable_primary(report)
    execution = (
        LabOrderTestExecution.objects.filter(test_line=line, is_deleted=False).order_by("-created_at").first()
        if line
        else None
    )
    return {
        "id": str(report.id),
        "order_id": str(order.id) if order else None,
        "order_number": order.order_number if order else None,
        "order_href": _order_href(order),
        "test_line_id": str(line.id) if line else None,
        "test_name": line.service.name if line and line.service_id else None,
        "patient_name": _patient_name(order),
        "patient_phone": _patient_phone(order),
        "lab_id": lab_id,
        "lab_name": lab_name or NOT_RECORDED,
        "branch_id": branch_id,
        "branch_name": branch_name or NOT_RECORDED,
        "report_number": _recorded(report.report_number),
        "status": report.status,
        "delivery_status": report.delivery_status,
        "revision_number": report.revision_number,
        "supersedes_id": str(report.supersedes_id) if report.supersedes_id else None,
        "last_reupload_reason": _recorded(report.last_reupload_reason),
        "created_at": _iso(report.created_at),
        "updated_at": _iso(report.updated_at),
        "uploaded_at": _recorded(_iso(report.uploaded_at)),
        "ready_at": _recorded(_iso(report.ready_at)),
        "delivered_at": _recorded(_iso(report.delivered_at)),
        "reviewed_at": _recorded(_iso(report.reviewed_at)),
        "has_usable_primary_artifact": artifact is not None,
        "primary_artifact_filename": _recorded(
            (artifact.original_filename or artifact.download_filename or artifact.stored_filename) if artifact else None
        ),
        "primary_artifact_type": artifact.artifact_type if artifact else NOT_RECORDED,
        "primary_artifact_uploaded_at": _recorded(_iso(artifact.uploaded_at) if artifact else None),
        "execution_id": str(execution.id) if execution else None,
        "execution_status": execution.execution_status if execution else NOT_RECORDED,
        "execution_href": f"/super-admin-dashboard/reports/executions/{execution.id}/" if execution else None,
    }


def serialize_delivery(log: LabReportDeliveryLog) -> dict:
    report = log.diagnostic_test_report
    line = report.order_test_line if report else None
    order = line.order if line else None
    assignment = getattr(order, "lab_assignment", None) if order else None
    branch = assignment.lab_branch if assignment else None
    lab_id, lab_name, branch_id, branch_name = _lab_from_branch(branch)
    return {
        "id": str(log.id),
        "report_id": str(report.id) if report else None,
        "report_href": f"/super-admin-dashboard/reports/{report.id}/" if report else None,
        "order_id": str(order.id) if order else None,
        "order_number": order.order_number if order else None,
        "order_href": _order_href(order),
        "test_name": line.service.name if line and line.service_id else None,
        "patient_name": _patient_name(order),
        "patient_phone": _patient_phone(order),
        "lab_id": lab_id,
        "lab_name": lab_name or NOT_RECORDED,
        "branch_id": branch_id,
        "branch_name": branch_name or NOT_RECORDED,
        "delivery_channel": _recorded(log.delivery_channel),
        "delivery_status": log.delivery_status,
        "recipient": mask_phone(log.recipient) or NOT_RECORDED,
        "sent_at": _recorded(_iso(log.sent_at)),
        "delivered_at": _recorded(_iso(log.delivered_at)),
        "viewed_at": _recorded(_iso(log.viewed_at)),
        "retry_count": log.retry_count,
        "last_retry_at": _recorded(_iso(log.last_retry_at)),
        "failure_reason": _recorded(log.failure_reason),
        "report_status": report.status if report else NOT_RECORDED,
        "report_delivery_status": report.delivery_status if report else NOT_RECORDED,
        "created_at": _iso(log.created_at),
    }


def overview_payload(params) -> dict:
    overview_params = {
        "period": params.get("period") or params.get("date") or "",
        "date_from": params.get("date_from") or "",
        "date_to": params.get("date_to") or "",
    }
    executions = list(filtered_executions(overview_params))
    reports = list(filtered_reports(overview_params))
    deliveries = list(filtered_deliveries(overview_params))
    execution_counts = {status: 0 for status, _label in TestExecutionStatus.choices}
    report_counts = {status: 0 for status, _label in ReportLifecycleStatus.choices}
    report_delivery_counts = {status: 0 for status, _label in DeliveryStatus.choices}
    log_counts = {status: 0 for status, _label in DeliveryStatus.choices}
    for row in executions:
        execution_counts[row.execution_status] = execution_counts.get(row.execution_status, 0) + 1
    for row in reports:
        report_counts[row.status] = report_counts.get(row.status, 0) + 1
        report_delivery_counts[row.delivery_status] = report_delivery_counts.get(row.delivery_status, 0) + 1
    for row in deliveries:
        log_counts[row.delivery_status] = log_counts.get(row.delivery_status, 0) + 1
    in_progress = sum(execution_counts[status] for status in IN_PROGRESS_EXECUTION_STATUSES)
    return {
        "total_executions": len(executions),
        "pending_executions": execution_counts[TestExecutionStatus.PENDING],
        "in_progress_executions": in_progress,
        "completed_executions": execution_counts[TestExecutionStatus.COMPLETED],
        "execution_status_counts": execution_counts,
        "active_reports": len(reports),
        "reports_pending_upload": report_counts[ReportLifecycleStatus.PENDING],
        "reports_in_progress": report_counts[ReportLifecycleStatus.IN_PROGRESS],
        "reports_ready": report_counts[ReportLifecycleStatus.READY],
        "reports_delivered": report_counts[ReportLifecycleStatus.DELIVERED],
        "reports_rejected": report_counts[ReportLifecycleStatus.REJECTED],
        "report_status_counts": report_counts,
        "report_delivery_pending": report_delivery_counts[DeliveryStatus.PENDING],
        "report_delivery_sent": report_delivery_counts[DeliveryStatus.SENT],
        "report_delivery_delivered": report_delivery_counts[DeliveryStatus.DELIVERED],
        "report_delivery_viewed": report_delivery_counts[DeliveryStatus.VIEWED],
        "report_delivery_failed": report_delivery_counts[DeliveryStatus.FAILED],
        "report_delivery_status_counts": report_delivery_counts,
        "delivery_logs": len(deliveries),
        "delivery_log_status_counts": log_counts,
        "open_reports_queue": open_reports_queue_count(),
        "date_fields": {
            "executions": "created_at",
            "reports": "created_at",
            "deliveries": "created_at",
        },
        "count_sources": {
            "total_executions": "LabOrderTestExecution",
            "active_reports": "DiagnosticTestReport active head",
            "delivery_logs": "LabReportDeliveryLog",
        },
        "unavailable": [
            "Execution lifecycle timestamps stay Not recorded until a writer stores them.",
            "Report lifecycle, report delivery_status, and delivery-log status are separate milestones.",
        ],
    }


def open_reports_queue_count() -> int:
    reports = active_reports_queryset()
    return reports.filter(~Q(status=ReportLifecycleStatus.DELIVERED) | Q(delivery_status=DeliveryStatus.FAILED)).count()


def get_execution(execution_id):
    try:
        return execution_queryset().get(pk=execution_id)
    except (LabOrderTestExecution.DoesNotExist, ValueError, TypeError):
        return None


def get_report(report_id):
    try:
        return DiagnosticTestReport.objects.select_related(
            "order_test_line",
            "order_test_line__service",
            "order_test_line__order",
            "order_test_line__order__patient_profile",
            "order_test_line__order__patient_profile__account",
            "order_test_line__order__patient_profile__account__user",
            "order_test_line__order__lab_assignment",
            "order_test_line__order__lab_assignment__lab_branch",
            "order_test_line__order__lab_assignment__lab_branch__organization",
            "supersedes",
        ).get(pk=report_id, deleted_at__isnull=True)
    except (DiagnosticTestReport.DoesNotExist, ValueError, TypeError):
        return None


def execution_detail_payload(execution: LabOrderTestExecution) -> dict:
    payload = serialize_execution(execution)
    payload["history"] = [
        {"label": "created_at", "value": _recorded(_iso(execution.created_at))},
        {"label": "updated_at", "value": _recorded(_iso(execution.updated_at))},
        {"label": "accepted_at", "value": _recorded(_iso(execution.accepted_at))},
        {"label": "started_at", "value": _recorded(_iso(execution.started_at))},
        {"label": "sample_collected_at", "value": _recorded(_iso(execution.sample_collected_at))},
        {"label": "processing_started_at", "value": _recorded(_iso(execution.processing_started_at))},
        {"label": "report_ready_at", "value": _recorded(_iso(execution.report_ready_at))},
        {"label": "completed_at", "value": _recorded(_iso(execution.completed_at))},
        {"label": "failed_at", "value": _recorded(_iso(execution.failed_at))},
        {"label": "cancelled_at", "value": _recorded(_iso(execution.cancelled_at))},
    ]
    return payload


def report_detail_payload(report: DiagnosticTestReport) -> dict:
    payload = serialize_report(report)
    payload["revisions"] = [
        {
            "id": str(row.id),
            "revision_number": row.revision_number,
            "status": row.status,
            "delivery_status": row.delivery_status,
            "supersedes_id": str(row.supersedes_id) if row.supersedes_id else None,
            "created_at": _iso(row.created_at),
            "deleted_at": _iso(row.deleted_at),
        }
        for row in DiagnosticTestReport.objects.filter(order_test_line=report.order_test_line).order_by("revision_number", "created_at")
    ]
    payload["deliveries"] = [
        serialize_delivery(log)
        for log in LabReportDeliveryLog.objects.filter(diagnostic_test_report=report, is_deleted=False).order_by("created_at")
    ]
    return payload


def exceptions_payload(params) -> dict:
    executions = list(filtered_executions(params))
    reports = list(filtered_reports(params))
    deliveries = list(filtered_deliveries(params))
    queues = {
        "execution_without_report": [],
        "report_pending_upload": [],
        "ready_without_primary_artifact": [],
        "failed_delivery": [],
        "missing_timestamps": [],
    }
    for execution in executions:
        report = get_active_report_for_line(execution.test_line)
        if report is None:
            item = serialize_execution(execution)
            item["reason"] = "Execution has no active report."
            queues["execution_without_report"].append(item)
    for report in reports:
        if report.status == ReportLifecycleStatus.PENDING:
            item = serialize_report(report)
            item["reason"] = "Report pending upload."
            queues["report_pending_upload"].append(item)
        if report.status == ReportLifecycleStatus.READY and _usable_primary(report) is None:
            item = serialize_report(report)
            item["reason"] = "Ready report has no usable primary artifact."
            queues["ready_without_primary_artifact"].append(item)
        if report.delivery_status == DeliveryStatus.FAILED:
            item = serialize_report(report)
            item["reason"] = "Report delivery_status is FAILED."
            queues["failed_delivery"].append(item)
        missing = []
        if report.status == ReportLifecycleStatus.READY and report.ready_at is None:
            missing.append("ready_at")
        if report.status == ReportLifecycleStatus.DELIVERED and report.delivered_at is None:
            missing.append("delivered_at")
        if missing:
            item = serialize_report(report)
            item["missing_fields"] = missing
            queues["missing_timestamps"].append(item)
    for log in deliveries:
        if log.delivery_status == DeliveryStatus.FAILED:
            item = serialize_delivery(log)
            item["reason"] = _recorded(log.failure_reason)
            queues["failed_delivery"].append(item)
        missing = []
        if log.delivery_status == DeliveryStatus.DELIVERED and log.delivered_at is None:
            missing.append("delivered_at")
        if log.delivery_status == DeliveryStatus.FAILED and not (log.failure_reason or "").strip():
            missing.append("failure_reason")
        if missing:
            item = serialize_delivery(log)
            item["missing_fields"] = missing
            queues["missing_timestamps"].append(item)
    queue = (params.get("queue") or "").strip()
    payload = {"queues": {key: len(value) for key, value in queues.items()}}
    if queue:
        payload["queue"] = queue
        payload["results"] = queues.get(queue, [])
    else:
        payload["results"] = []
        payload.update(queues)
    return payload
