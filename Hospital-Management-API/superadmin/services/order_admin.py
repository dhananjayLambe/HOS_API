"""Super Admin diagnostic order monitoring, lookup, and tracking."""

from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta

from django.db.models import Prefetch, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from diagnostics_engine.models.choices import OrderStatus, ReportLifecycleStatus
from diagnostics_engine.models.orders import DiagnosticOrder, DiagnosticOrderItem, DiagnosticOrderTestLine
from diagnostics_engine.models.reports import DiagnosticTestReport
from labs.choices.tracking import DeliveryStatus
from labs.choices.workflow import CollectionStatus, LabAssignmentStatus
from labs.models.lab_auth import LabOrganization
from labs.models.lab_tracking import LabReportDeliveryLog
from labs.models.lab_workflow import LabOrderTestExecution
from patient_account.models import PatientAccount, PatientProfile

try:
    from business_audit.services.business_audit_service import BusinessAuditService
except Exception:  # pragma: no cover
    BusinessAuditService = None

VERIFY_SENTENCE = "Status requires verification with the laboratory."
TERMINAL_ORDER = {OrderStatus.COMPLETED, OrderStatus.CANCELLED}


def _audit(event: str, resource_id: str, actor, remarks: str) -> None:
    if BusinessAuditService is None:
        return
    try:
        BusinessAuditService.record(
            action="workflow.completed",
            event=event,
            workflow_type="Marketplace",
            workflow_instance_id=str(resource_id),
            category="Marketplace",
            domain="superadmin",
            service="order_admin",
            operation=event,
            resource_type="Workflow",
            resource_id=str(resource_id),
            organization_id=str(resource_id),
            status="Completed",
            outcome="Success",
            actor_type="Admin",
            user_id=str(actor.id) if actor else None,
            remarks=remarks,
            validate_references=False,
        )
    except Exception:
        return


def _iso(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _related(obj, attr):
    if obj is None:
        return None
    try:
        return getattr(obj, attr)
    except Exception:
        return None


def _actor_name(user) -> str | None:
    if user is None:
        return None
    name = (user.get_full_name() or "").strip()
    return name or user.username


def normalize_mobile(value: str) -> str:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits


def _tz():
    return timezone.get_current_timezone()


def _day_bounds(day):
    start = timezone.make_aware(datetime.combine(day, time.min), _tz())
    end = start + timedelta(days=1)
    return start, end


def period_bounds(params):
    period = (params.get("period") or params.get("date") or "").strip().lower()
    today = timezone.localdate()
    if period in {"", "all"}:
        date_from = parse_date((params.get("date_from") or "").strip())
        date_to = parse_date((params.get("date_to") or "").strip())
        if date_from or date_to:
            start = _day_bounds(date_from)[0] if date_from else None
            end = _day_bounds(date_to)[1] if date_to else None
            return start, end
        return None, None
    if period == "today":
        return _day_bounds(today)
    if period == "yesterday":
        return _day_bounds(today - timedelta(days=1))
    if period in {"week", "this_week"}:
        start_day = today - timedelta(days=today.weekday())
        return _day_bounds(start_day)[0], _day_bounds(today)[1]
    if period in {"month", "this_month"}:
        start_day = today.replace(day=1)
        return _day_bounds(start_day)[0], _day_bounds(today)[1]
    if period == "last_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        start_prev = last_prev.replace(day=1)
        return _day_bounds(start_prev)[0], _day_bounds(last_prev)[1]
    if period == "custom":
        date_from = parse_date((params.get("date_from") or "").strip())
        date_to = parse_date((params.get("date_to") or "").strip())
        start = _day_bounds(date_from)[0] if date_from else None
        end = _day_bounds(date_to)[1] if date_to else None
        return start, end
    return None, None


def order_queryset():
    return (
        DiagnosticOrder.objects.select_related(
            "patient_profile",
            "patient_profile__account",
            "patient_profile__account__user",
            "doctor",
            "doctor__user",
            "encounter",
            "encounter__clinic",
            "branch",
            "branch__organization",
            "branch__address",
            "lab_assignment",
            "lab_assignment__lab_branch",
            "lab_assignment__lab_branch__organization",
            "lab_assignment__assigned_by",
            "collection_request",
            "collection_request__assigned_phlebotomist",
            "visit_appointment",
        )
        .prefetch_related(
            Prefetch("items", queryset=DiagnosticOrderItem.objects.order_by("display_order", "created_at")),
            Prefetch(
                "test_lines",
                queryset=DiagnosticOrderTestLine.objects.select_related("service").prefetch_related(
                    Prefetch(
                        "test_reports",
                        queryset=DiagnosticTestReport.objects.order_by("-revision_number", "-created_at"),
                    ),
                    Prefetch(
                        "lab_test_executions",
                        queryset=LabOrderTestExecution.objects.order_by("-created_at"),
                    ),
                    "sample_tracking",
                ),
            ),
            "routing_events",
        )
        .order_by("-created_at")
    )


def _assignment(order):
    return _related(order, "lab_assignment")


def _collection(order):
    return _related(order, "collection_request")


def _visit(order):
    return _related(order, "visit_appointment")


def _branch(order):
    assignment = _assignment(order)
    if assignment is not None:
        return assignment.lab_branch
    return order.branch


def _lab_org(order):
    branch = _branch(order)
    return getattr(branch, "organization", None) if branch is not None else None


def _patient_mobile(order) -> str | None:
    profile = order.patient_profile
    account = getattr(profile, "account", None)
    user = getattr(account, "user", None)
    return getattr(user, "username", None)


def _self_profile(account: PatientAccount) -> PatientProfile | None:
    profiles = list(account.profiles.all())
    for profile in profiles:
        if profile.relation == "self":
            return profile
    return profiles[0] if profiles else None


def _active_report(line) -> DiagnosticTestReport | None:
    reports = [row for row in line.test_reports.all() if getattr(row, "deleted_at", None) is None]
    return reports[0] if reports else None


def _active_execution(line) -> LabOrderTestExecution | None:
    rows = list(line.lab_test_executions.all())
    return rows[0] if rows else None


def _sample_tracking(line):
    return _related(line, "sample_tracking")


def collected_at_for(order):
    collection = _collection(order)
    if collection is not None and collection.collected_at:
        return collection.collected_at
    visit = _visit(order)
    if visit is not None and visit.checked_in_at:
        return visit.checked_in_at
    return None


def received_at_for(order):
    times = []
    for line in order.test_lines.all():
        tracking = _sample_tracking(line)
        if tracking is not None and tracking.received_at_lab:
            times.append(tracking.received_at_lab)
    return min(times) if times else None


def _test_names(order) -> list[str]:
    names = []
    for item in order.items.all():
        if item.name_snapshot:
            names.append(item.name_snapshot)
    if names:
        return names
    return [line.service.name for line in order.test_lines.all() if line.service_id]


def _report_rollup(order) -> str:
    reports = []
    for line in order.test_lines.all():
        report = _active_report(line)
        if report is not None:
            reports.append(report)
    if not reports:
        return "pending"
    statuses = {row.status for row in reports}
    deliveries = {row.delivery_status for row in reports}
    if statuses == {ReportLifecycleStatus.DELIVERED} or deliveries == {DeliveryStatus.DELIVERED}:
        return "delivered"
    if ReportLifecycleStatus.REJECTED in statuses or DeliveryStatus.FAILED in deliveries:
        return "rejected"
    if ReportLifecycleStatus.READY in statuses or ReportLifecycleStatus.DELIVERED in statuses:
        if ReportLifecycleStatus.DELIVERED in statuses and len(statuses) > 1:
            return "partial"
        if all(row.status in {ReportLifecycleStatus.READY, ReportLifecycleStatus.DELIVERED} for row in reports):
            if any(row.status == ReportLifecycleStatus.DELIVERED or row.delivery_status == DeliveryStatus.DELIVERED for row in reports):
                if all(row.status == ReportLifecycleStatus.DELIVERED or row.delivery_status == DeliveryStatus.DELIVERED for row in reports):
                    return "delivered"
                return "partial"
            return "ready"
        return "partial"
    if ReportLifecycleStatus.IN_PROGRESS in statuses:
        return "processing"
    return "pending"


def _collection_state(order) -> str | None:
    collection = _collection(order)
    if collection is not None:
        return collection.collection_status
    visit = _visit(order)
    if visit is not None:
        return visit.status
    return None


def expected_tat_hours(order) -> int | None:
    hours = []
    branch = _branch(order)
    branch_hours = getattr(branch, "report_delivery_hours", None) if branch is not None else None
    for line in order.test_lines.all():
        service = line.service
        value = branch_hours or None
        if not value and service is not None:
            value = getattr(service, "tat_hours_default", None)
        if value:
            hours.append(int(value))
    if hours:
        return max(hours)
    if branch_hours:
        return int(branch_hours)
    return None


def _overdue_anchor(order):
    assignment = _assignment(order)
    if assignment is not None and assignment.accepted_at:
        return assignment.accepted_at
    collected = collected_at_for(order)
    if collected:
        return collected
    return order.created_at


def overdue_flags(order) -> dict:
    tat = expected_tat_hours(order)
    now = timezone.now()
    report_overdue = False
    processing_overdue = False
    if tat:
        anchor = _overdue_anchor(order)
        reports_ready = _report_rollup(order) in {"ready", "delivered"}
        if anchor and not reports_ready and order.status not in TERMINAL_ORDER:
            report_overdue = now > anchor + timedelta(hours=tat)
        collected = collected_at_for(order)
        if collected and order.status not in {OrderStatus.COMPLETED, OrderStatus.CANCELLED, OrderStatus.REPORT_READY}:
            processing_overdue = now > collected + timedelta(hours=tat) and order.status in {
                OrderStatus.SAMPLE_COLLECTED,
                OrderStatus.IN_PROCESSING,
                OrderStatus.CONFIRMED,
            }
    return {
        "tat_hours": tat,
        "report_overdue": report_overdue,
        "processing_overdue": processing_overdue,
    }


def last_activity_at(order):
    stamps = [order.updated_at, order.created_at]
    assignment = _assignment(order)
    if assignment is not None:
        stamps.extend([assignment.updated_at, assignment.accepted_at, assignment.rejected_at, assignment.assigned_at])
    collection = _collection(order)
    if collection is not None:
        stamps.extend([collection.updated_at, collection.collected_at, collection.failed_at])
    visit = _visit(order)
    if visit is not None:
        stamps.extend([visit.updated_at, visit.checked_in_at, visit.confirmed_at])
    for line in order.test_lines.all():
        report = _active_report(line)
        if report is not None:
            stamps.extend([report.updated_at, report.ready_at, report.delivered_at])
    stamps = [stamp for stamp in stamps if stamp]
    return max(stamps) if stamps else order.created_at


def support_sentence(order) -> str:
    assignment = _assignment(order)
    reports = [_active_report(line) for line in order.test_lines.all()]
    reports = [row for row in reports if row is not None]
    executions = [_active_execution(line) for line in order.test_lines.all()]
    executions = [row for row in executions if row is not None]
    completed = sum(1 for row in executions if row.execution_status in {"completed", "report_ready"})
    processing = sum(1 for row in executions if row.execution_status in {"in_processing", "sample_collected", "accepted"})
    ready_not_delivered = any(
        row.status == ReportLifecycleStatus.READY and row.delivery_status != DeliveryStatus.DELIVERED for row in reports
    )
    if order.status == OrderStatus.CANCELLED:
        return "This order was cancelled."
    if assignment is not None and assignment.status == LabAssignmentStatus.PENDING:
        return "The lab has not accepted your order yet."
    if assignment is None and order.routing_status in {"awaiting_assignment", "routing_in_progress"}:
        return "The lab has not accepted your order yet."
    if completed and processing:
        remaining = processing
        complete_word = "One test is" if completed == 1 else f"{completed} tests are"
        remain_word = "one test is" if remaining == 1 else f"{remaining} tests are"
        return f"{complete_word} complete and {remain_word} still being processed."
    if ready_not_delivered:
        return "Your report is ready but has not yet been delivered."
    if received_at_for(order) and order.status == OrderStatus.IN_PROCESSING:
        return "Your sample has reached the laboratory and testing is in progress."
    if order.status == OrderStatus.COMPLETED and _report_rollup(order) == "delivered":
        return "Your report has been delivered."
    if collected_at_for(order) and order.status == OrderStatus.SAMPLE_COLLECTED:
        return "Your sample has been collected."
    return VERIFY_SENTENCE


def serialize_list_row(order) -> dict:
    assignment = _assignment(order)
    branch = _branch(order)
    org = _lab_org(order)
    profile = order.patient_profile
    flags = overdue_flags(order)
    return {
        "id": str(order.id),
        "order_number": order.order_number,
        "created_at": _iso(order.created_at),
        "patient_name": profile.get_full_name().strip() if profile else None,
        "patient_id": profile.public_id if profile else None,
        "patient_relation": profile.relation if profile else None,
        "mobile": _patient_mobile(order),
        "doctor_name": order.doctor.get_name.strip() if order.doctor_id else None,
        "clinic_name": order.encounter.clinic.name if order.encounter_id and order.encounter.clinic_id else None,
        "lab_name": org.display_name or org.organization_name if org else None,
        "lab_id": str(org.id) if org else None,
        "branch_name": branch.branch_name if branch else None,
        "branch_code": branch.branch_code if branch else None,
        "branch_id": str(branch.id) if branch else None,
        "test_count": order.test_lines.count() or order.items.count(),
        "test_names": _test_names(order),
        "collection_mode": order.sample_collection_mode,
        "order_status": order.status,
        "routing_status": order.routing_status,
        "assignment_status": assignment.status if assignment else None,
        "collection_status": _collection_state(order),
        "report_status": _report_rollup(order),
        "last_update": _iso(last_activity_at(order)),
        "source": order.source,
        "report_overdue": flags["report_overdue"],
        "processing_overdue": flags["processing_overdue"],
    }


def _timeline_event(key, label, stamp, detail=None, actor=None):
    if not stamp:
        return None
    return {
        "key": key,
        "label": label,
        "at": _iso(stamp),
        "detail": detail,
        "actor": actor,
    }


def build_timeline(order) -> list[dict]:
    events = []
    created = _timeline_event("created", "Order created", order.created_at, "Doctor submitted diagnostic tests.")
    if created:
        events.append(created)
    assignment = _assignment(order)
    branch = _branch(order)
    org = _lab_org(order)
    lab_label = None
    if org and branch:
        lab_label = f"{org.display_name or org.organization_name} — {branch.branch_name}"
    if assignment is not None:
        assigned = _timeline_event(
            "assigned",
            "Lab assigned",
            assignment.assigned_at,
            lab_label,
            _actor_name(assignment.assigned_by),
        )
        if assigned:
            events.append(assigned)
        accepted = _timeline_event("accepted", "Lab accepted", assignment.accepted_at, "Lab accepted the order.")
        if accepted:
            events.append(accepted)
        rejected = _timeline_event(
            "rejected",
            "Lab rejected",
            assignment.rejected_at,
            assignment.rejection_reason,
        )
        if rejected:
            events.append(rejected)
    collection = _collection(order)
    if collection is not None:
        if collection.confirmed_date:
            stamp = timezone.make_aware(datetime.combine(collection.confirmed_date, time.min), _tz())
            events.append(
                _timeline_event(
                    "collection_confirmed",
                    "Sample collection confirmed",
                    stamp,
                    collection.confirmed_slot,
                )
            )
        collected = _timeline_event("collected", "Sample collected", collection.collected_at, "Collection recorded by lab.")
        if collected:
            events.append(collected)
        failed = _timeline_event("collection_failed", "Collection failed", collection.failed_at, collection.cancellation_reason)
        if failed:
            events.append(failed)
    visit = _visit(order)
    if visit is not None:
        confirmed = _timeline_event("visit_confirmed", "Lab visit confirmed", visit.confirmed_at, visit.appointment_slot)
        if confirmed:
            events.append(confirmed)
        checked = _timeline_event("checked_in", "Patient checked in", visit.checked_in_at)
        if checked:
            events.append(checked)
        no_show = _timeline_event("no_show", "Patient did not attend", visit.no_show_at)
        if no_show:
            events.append(no_show)
    received = _timeline_event("received", "Sample received at laboratory", received_at_for(order))
    if received:
        events.append(received)
    ready_times = []
    delivered_times = []
    sent_times = []
    for line in order.test_lines.all():
        report = _active_report(line)
        if report is None:
            continue
        if report.ready_at:
            ready_times.append(report.ready_at)
        if report.delivered_at:
            delivered_times.append(report.delivered_at)
        for log in LabReportDeliveryLog.objects.filter(diagnostic_test_report=report).order_by("created_at"):
            if log.sent_at:
                sent_times.append(log.sent_at)
            if log.delivered_at:
                delivered_times.append(log.delivered_at)
    if ready_times:
        events.append(_timeline_event("report_ready", "Report ready", min(ready_times)))
    if sent_times:
        events.append(_timeline_event("report_sent", "Report sent", min(sent_times)))
    if delivered_times:
        events.append(_timeline_event("report_delivered", "Report delivered", min(delivered_times)))
    cancelled = _timeline_event("cancelled", "Order cancelled", order.cancelled_at, order.cancelled_reason)
    if cancelled:
        events.append(cancelled)
    events = [event for event in events if event]
    events.sort(key=lambda item: item["at"] or "")
    return events


def _lab_contact(order) -> dict | None:
    branch = _branch(order)
    org = _lab_org(order)
    if branch is None and org is None:
        return None
    address = _related(branch, "address") if branch is not None else None
    return {
        "lab_id": str(org.id) if org else None,
        "lab_name": (org.display_name or org.organization_name) if org else None,
        "lab_phone": org.primary_contact_number if org else None,
        "branch_id": str(branch.id) if branch else None,
        "branch_name": branch.branch_name if branch else None,
        "branch_code": branch.branch_code if branch else None,
        "branch_phone": None,
        "address": {
            "address_line_1": address.address_line_1,
            "city": address.city,
            "state": address.state,
            "pincode": address.pincode,
        }
        if address
        else None,
        "href": f"/super-admin-dashboard/labs/{org.id}/" if org else None,
    }


def serialize_detail(order, actor=None) -> dict:
    _audit(
        "superadmin.order.detail_viewed",
        str(order.id),
        actor,
        "Super Admin viewed diagnostic order tracking fields.",
    )
    row = serialize_list_row(order)
    collection = _collection(order)
    visit = _visit(order)
    tests = []
    communications = []
    exceptions = []
    for line in order.test_lines.all():
        execution = _active_execution(line)
        report = _active_report(line)
        tests.append(
            {
                "id": str(line.id),
                "name": line.service.name if line.service_id else None,
                "line_status": line.status,
                "execution_status": execution.execution_status if execution else None,
                "report_status": report.status if report else "pending",
                "delivery_status": report.delivery_status if report else None,
                "ready_at": _iso(report.ready_at) if report else None,
                "delivered_at": _iso(report.delivered_at) if report else None,
                "revision_number": report.revision_number if report else None,
                "rejection_reason": execution.rejection_reason if execution else None,
            }
        )
        if report is not None:
            for log in LabReportDeliveryLog.objects.filter(diagnostic_test_report=report).order_by("created_at"):
                communications.append(
                    {
                        "channel": log.delivery_channel,
                        "status": log.delivery_status,
                        "sent_at": _iso(log.sent_at),
                        "delivered_at": _iso(log.delivered_at),
                        "viewed_at": _iso(log.viewed_at),
                        "failure_reason": log.failure_reason,
                    }
                )
                if log.delivery_status == DeliveryStatus.FAILED:
                    exceptions.append({"type": "report_delivery_failed", "reason": log.failure_reason})
        if execution is not None and execution.rejection_reason:
            exceptions.append({"type": "test_rejected", "reason": execution.rejection_reason})
    assignment = _assignment(order)
    if assignment is not None and assignment.rejection_reason:
        exceptions.append({"type": "lab_rejected", "reason": assignment.rejection_reason})
    if collection is not None and collection.collection_status == CollectionStatus.FAILED:
        exceptions.append({"type": "collection_failed", "reason": collection.cancellation_reason})
    if order.routing_status in {"routing_failed", "no_match_found"}:
        exceptions.append({"type": order.routing_status, "reason": None})
    if order.cancelled_reason:
        exceptions.append({"type": "cancelled", "reason": order.cancelled_reason})

    collection_block = None
    if collection is not None:
        staff = collection.assigned_phlebotomist
        collection_block = {
            "mode": "home",
            "status": collection.collection_status,
            "address": collection.address_snapshot or None,
            "preferred_date": _iso(collection.preferred_date),
            "preferred_slot": collection.preferred_slot,
            "confirmed_date": _iso(collection.confirmed_date),
            "confirmed_slot": collection.confirmed_slot,
            "staff_name": str(staff) if staff else None,
            "collected_at": _iso(collection.collected_at),
            "failed_at": _iso(collection.failed_at),
            "failure_reason": collection.cancellation_reason,
        }
    elif visit is not None:
        collection_block = {
            "mode": "lab",
            "status": visit.status,
            "appointment_date": _iso(visit.appointment_date),
            "appointment_slot": visit.appointment_slot,
            "confirmed_at": _iso(visit.confirmed_at),
            "checked_in_at": _iso(visit.checked_in_at),
            "no_show_at": _iso(visit.no_show_at),
            "cancelled_at": _iso(visit.cancelled_at),
            "cancellation_reason": visit.cancellation_reason,
        }

    flags = overdue_flags(order)
    row.update(
        {
            "support_sentence": support_sentence(order),
            "final_amount": str(order.final_amount),
            "total_amount_snapshot": str(order.total_amount_snapshot),
            "patient_agreed_to_booking": order.patient_agreed_to_booking,
            "patient_agreed_at": _iso(order.patient_agreed_at),
            "patient_agreed_amount": str(order.patient_agreed_amount) if order.patient_agreed_amount is not None else None,
            "booking_info_source": order.booking_info_source,
            "accepted_by_lab": order.accepted_by_lab,
            "accepted_at": _iso(assignment.accepted_at if assignment and assignment.accepted_at else order.accepted_at),
            "price_snapshots": [
                {
                    "name": item.name_snapshot,
                    "price_snapshot": str(item.price_snapshot),
                    "line_type": item.line_type,
                }
                for item in order.items.all()
            ],
            "timeline": build_timeline(order),
            "tests": tests,
            "collection": collection_block,
            "lab_contact": _lab_contact(order),
            "communications": communications,
            "exceptions": exceptions,
            "tat_hours": flags["tat_hours"],
            "call_href": f"tel:{_patient_mobile(order)}" if _patient_mobile(order) else None,
        }
    )
    return row


def _matches_search(order, search: str) -> bool:
    needle = search.strip().lower()
    if not needle:
        return True
    row = serialize_list_row(order)
    haystacks = [
        row["order_number"],
        row["patient_name"] or "",
        row["patient_id"] or "",
        row["mobile"] or "",
        row["lab_name"] or "",
        row["branch_code"] or "",
        row["doctor_name"] or "",
        row["clinic_name"] or "",
    ]
    return any(needle in str(value).lower() for value in haystacks)


def filtered_orders(params):
    qs = order_queryset()
    start, end = period_bounds(params)
    if start:
        qs = qs.filter(created_at__gte=start)
    if end:
        qs = qs.filter(created_at__lt=end)
    status = (params.get("status") or params.get("order_status") or "").strip()
    routing = (params.get("routing_status") or "").strip()
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    branch_id = (params.get("branch") or params.get("branch_id") or "").strip()
    collection_mode = (params.get("collection_mode") or "").strip()
    report_status = (params.get("report_status") or "").strip()
    patient_city = (params.get("patient_city") or "").strip()
    lab_city = (params.get("lab_city") or params.get("city") or "").strip()
    doctor_id = (params.get("doctor") or params.get("doctor_id") or "").strip()
    exception = (params.get("exception") or "").strip()
    search = (params.get("search") or params.get("q") or "").strip()
    account_id = (params.get("account_id") or "").strip()

    if status:
        qs = qs.filter(status=status)
    if routing:
        qs = qs.filter(routing_status=routing)
    if lab_id:
        qs = qs.filter(Q(branch__organization_id=lab_id) | Q(lab_assignment__lab_branch__organization_id=lab_id))
    if branch_id:
        qs = qs.filter(Q(branch_id=branch_id) | Q(lab_assignment__lab_branch_id=branch_id))
    if collection_mode:
        qs = qs.filter(sample_collection_mode=collection_mode)
    if doctor_id:
        qs = qs.filter(doctor_id=doctor_id)
    if account_id:
        qs = qs.filter(patient_profile__account_id=account_id)
    if lab_city:
        qs = qs.filter(Q(branch__address__city__iexact=lab_city) | Q(lab_assignment__lab_branch__address__city__iexact=lab_city))
    if search:
        mobile = normalize_mobile(search)
        search_q = (
            Q(order_number__icontains=search)
            | Q(patient_profile__first_name__icontains=search)
            | Q(patient_profile__last_name__icontains=search)
            | Q(patient_profile__public_id__icontains=search)
            | Q(doctor__user__first_name__icontains=search)
            | Q(doctor__user__last_name__icontains=search)
            | Q(branch__organization__organization_name__icontains=search)
            | Q(branch__organization__display_name__icontains=search)
            | Q(branch__branch_code__icontains=search)
            | Q(lab_assignment__lab_branch__branch_code__icontains=search)
        )
        if mobile:
            search_q |= Q(patient_profile__account__user__username__icontains=mobile)
        qs = qs.filter(search_q).distinct()

    rows = list(qs)
    if search:
        rows = [order for order in rows if _matches_search(order, search) or (normalize_mobile(search) and normalize_mobile(search) in (_patient_mobile(order) or ""))]
    if report_status:
        rows = [order for order in rows if _report_rollup(order) == report_status]
    if patient_city:
        filtered = []
        for order in rows:
            collection = _collection(order)
            city = ""
            if collection and isinstance(collection.address_snapshot, dict):
                city = str(collection.address_snapshot.get("city") or "")
            if city.lower() == patient_city.lower():
                filtered.append(order)
        rows = filtered
    if exception:
        rows = [order for order in rows if _matches_exception(order, exception)]
    return rows


def _matches_exception(order, exception: str) -> bool:
    flags = overdue_flags(order)
    assignment = _assignment(order)
    collection = _collection(order)
    if exception in {"delayed", "report_overdue"}:
        return flags["report_overdue"]
    if exception == "processing_overdue":
        return flags["processing_overdue"]
    if exception in {"rejected", "lab_rejected"}:
        return assignment is not None and assignment.status == LabAssignmentStatus.REJECTED
    if exception in {"no_assignment", "awaiting_assignment"}:
        return order.routing_status == "awaiting_assignment" or assignment is None
    if exception == "routing_failed":
        return order.routing_status in {"routing_failed", "no_match_found"}
    if exception == "awaiting_lab_acceptance":
        return assignment is not None and assignment.status == LabAssignmentStatus.PENDING
    if exception == "collection_failed":
        return collection is not None and collection.collection_status == CollectionStatus.FAILED
    if exception == "partial":
        return order.status == OrderStatus.PARTIAL
    if exception == "report_ready_not_delivered":
        return _report_rollup(order) == "ready"
    return True


def get_order(order_id):
    try:
        return order_queryset().get(pk=order_id)
    except (DiagnosticOrder.DoesNotExist, ValueError, TypeError):
        return None


def overview_payload(params) -> dict:
    orders = filtered_orders(params)
    counts = {
        "total_orders": len(orders),
        "confirmed": 0,
        "awaiting_assignment": 0,
        "assigned": 0,
        "pending_lab_acceptance": 0,
        "sample_collection_pending": 0,
        "in_processing": 0,
        "reports_ready": 0,
        "partially_completed": 0,
        "completed": 0,
        "cancelled": 0,
        "created": 0,
    }
    lab_map: dict[str, dict] = {}
    for order in orders:
        if order.status == OrderStatus.CREATED:
            counts["created"] += 1
        if order.status == OrderStatus.CONFIRMED:
            counts["confirmed"] += 1
        if order.routing_status == "awaiting_assignment":
            counts["awaiting_assignment"] += 1
        if order.routing_status == "assigned":
            counts["assigned"] += 1
        assignment = _assignment(order)
        if assignment is not None and assignment.status == LabAssignmentStatus.PENDING:
            counts["pending_lab_acceptance"] += 1
        collection = _collection(order)
        visit = _visit(order)
        if (collection is not None and collection.collection_status not in {CollectionStatus.COLLECTED, CollectionStatus.CANCELLED}) or (
            visit is not None and visit.status not in {"COMPLETED", "CANCELLED", "NO_SHOW"}
        ):
            counts["sample_collection_pending"] += 1
        if order.status == OrderStatus.IN_PROCESSING:
            counts["in_processing"] += 1
        if order.status == OrderStatus.REPORT_READY or _report_rollup(order) == "ready":
            counts["reports_ready"] += 1
        if order.status == OrderStatus.PARTIAL:
            counts["partially_completed"] += 1
        if order.status == OrderStatus.COMPLETED:
            counts["completed"] += 1
        if order.status == OrderStatus.CANCELLED:
            counts["cancelled"] += 1
        org = _lab_org(order)
        if org is None:
            continue
        key = str(org.id)
        row = lab_map.setdefault(
            key,
            {
                "id": key,
                "name": org.display_name or org.organization_name,
                "total": 0,
                "processing": 0,
                "completed": 0,
                "pending": 0,
            },
        )
        row["total"] += 1
        if order.status == OrderStatus.IN_PROCESSING:
            row["processing"] += 1
        if order.status == OrderStatus.COMPLETED:
            row["completed"] += 1
        if order.status not in TERMINAL_ORDER:
            row["pending"] += 1
    counts["lab_summary"] = sorted(lab_map.values(), key=lambda item: (-item["total"], item["name"] or ""))
    counts["in_progress"] = counts["in_processing"]
    return counts


def lookup_payload(params, actor=None) -> dict:
    mobile = normalize_mobile(params.get("mobile") or params.get("search") or "")
    account_id = (params.get("account_id") or "").strip()
    if not mobile and not account_id:
        return {"matches": [], "account": None, "orders": []}
    accounts = PatientAccount.objects.select_related("user").prefetch_related("profiles")
    if account_id:
        accounts = accounts.filter(pk=account_id)
    elif mobile:
        accounts = accounts.filter(Q(user__username=mobile) | Q(alternate_mobile=mobile) | Q(alternate_mobile=f"91{mobile}"))
    matches = []
    for account in accounts:
        profile = _self_profile(account)
        order_qs = DiagnosticOrder.objects.filter(patient_profile__account=account)
        matches.append(
            {
                "account_id": str(account.id),
                "name": profile.get_full_name().strip() if profile else None,
                "patient_id": profile.public_id if profile else None,
                "mobile": account.user.username,
                "total_orders": order_qs.count(),
                "active_orders": order_qs.exclude(status__in=TERMINAL_ORDER).count(),
            }
        )
    lookup_id = account_id or (str(matches[0]["account_id"]) if len(matches) == 1 else str(uuid.uuid5(uuid.NAMESPACE_URL, f"superadmin-order-lookup:{mobile}")))
    _audit(
        "superadmin.order.lookup",
        lookup_id,
        actor,
        "Super Admin looked up diagnostic orders by patient mobile.",
    )
    if len(matches) != 1 and not account_id:
        return {"matches": matches, "account": None, "orders": []}
    selected = matches[0] if matches else None
    if selected is None:
        return {"matches": [], "account": None, "orders": []}
    orders = filtered_orders({"account_id": selected["account_id"]})
    return {
        "matches": matches,
        "account": selected,
        "orders": [serialize_list_row(order) for order in orders],
    }


def pending_actions_payload(params) -> dict:
    orders = filtered_orders({k: v for k, v in params.items() if k != "queue"})
    queues = {
        "awaiting_assignment": [],
        "routing_failed": [],
        "awaiting_lab_acceptance": [],
        "collection_confirmation_pending": [],
        "collection_failed": [],
        "sample_not_received": [],
        "processing_overdue": [],
        "report_overdue": [],
        "report_ready_not_delivered": [],
        "partial_orders": [],
    }
    for order in orders:
        row = serialize_list_row(order)
        assignment = _assignment(order)
        collection = _collection(order)
        visit = _visit(order)
        flags = overdue_flags(order)
        if order.routing_status == "awaiting_assignment" or (assignment is None and order.status not in TERMINAL_ORDER):
            queues["awaiting_assignment"].append(row)
        if order.routing_status in {"routing_failed", "no_match_found"}:
            queues["routing_failed"].append(row)
        if assignment is not None and assignment.status == LabAssignmentStatus.PENDING:
            queues["awaiting_lab_acceptance"].append(row)
        if collection is not None and not collection.confirmed_date and collection.collection_status == CollectionStatus.PENDING:
            queues["collection_confirmation_pending"].append(row)
        if visit is not None and visit.status == "PENDING":
            queues["collection_confirmation_pending"].append(row)
        if collection is not None and collection.collection_status == CollectionStatus.FAILED:
            queues["collection_failed"].append(row)
        if collected_at_for(order) and not received_at_for(order) and order.status not in TERMINAL_ORDER:
            queues["sample_not_received"].append(row)
        if flags["processing_overdue"]:
            queues["processing_overdue"].append(row)
        if flags["report_overdue"]:
            queues["report_overdue"].append(row)
        if _report_rollup(order) == "ready":
            queues["report_ready_not_delivered"].append(row)
        if order.status == OrderStatus.PARTIAL:
            queues["partial_orders"].append(row)
    queue = (params.get("queue") or "").strip()
    summary = {key: len(value) for key, value in queues.items()}
    if queue in queues:
        return {"queues": summary, "queue": queue, "results": queues[queue]}
    return {"queues": summary, "results": []}


def _avg_seconds(pairs):
    values = [(end - start).total_seconds() for start, end in pairs if start and end and end >= start]
    if not values:
        return None
    return round(sum(values) / len(values) / 3600, 2)


def lab_monitoring_rows(params) -> list[dict]:
    orders = filtered_orders(params)
    grouped: dict[str, dict] = {}
    for order in orders:
        org = _lab_org(order)
        if org is None:
            continue
        key = str(org.id)
        row = grouped.setdefault(
            key,
            {
                "id": key,
                "name": org.display_name or org.organization_name,
                "total": 0,
                "pending_acceptance": 0,
                "processing": 0,
                "completed": 0,
                "rejected": 0,
                "report_overdue": 0,
                "acceptance_pairs": [],
                "collection_pairs": [],
                "report_pairs": [],
                "branches": {},
            },
        )
        assignment = _assignment(order)
        branch = _branch(order)
        row["total"] += 1
        if assignment is not None and assignment.status == LabAssignmentStatus.PENDING:
            row["pending_acceptance"] += 1
        if order.status == OrderStatus.IN_PROCESSING:
            row["processing"] += 1
        if order.status == OrderStatus.COMPLETED:
            row["completed"] += 1
        if assignment is not None and assignment.status == LabAssignmentStatus.REJECTED:
            row["rejected"] += 1
        if overdue_flags(order)["report_overdue"]:
            row["report_overdue"] += 1
        if assignment is not None:
            row["acceptance_pairs"].append((assignment.assigned_at, assignment.accepted_at))
        collected = collected_at_for(order)
        row["collection_pairs"].append((assignment.accepted_at if assignment else None, collected))
        ready_times = []
        for line in order.test_lines.all():
            report = _active_report(line)
            if report is not None and report.ready_at:
                ready_times.append(report.ready_at)
        if ready_times:
            row["report_pairs"].append((assignment.accepted_at if assignment else order.created_at, min(ready_times)))
        if branch is not None:
            branch_row = row["branches"].setdefault(
                str(branch.id),
                {
                    "id": str(branch.id),
                    "name": branch.branch_name,
                    "code": branch.branch_code,
                    "total": 0,
                    "completed": 0,
                    "pending": 0,
                },
            )
            branch_row["total"] += 1
            if order.status == OrderStatus.COMPLETED:
                branch_row["completed"] += 1
            if order.status not in TERMINAL_ORDER:
                branch_row["pending"] += 1
    results = []
    for row in grouped.values():
        results.append(
            {
                "id": row["id"],
                "name": row["name"],
                "total": row["total"],
                "pending_acceptance": row["pending_acceptance"],
                "processing": row["processing"],
                "completed": row["completed"],
                "rejected": row["rejected"],
                "report_overdue": row["report_overdue"],
                "avg_acceptance_hours": _avg_seconds(row["acceptance_pairs"]),
                "avg_collection_hours": _avg_seconds(row["collection_pairs"]),
                "avg_report_hours": _avg_seconds(row["report_pairs"]),
                "branches": sorted(row["branches"].values(), key=lambda item: (-item["total"], item["name"] or "")),
            }
        )
    return sorted(results, key=lambda item: (-item["total"], item["name"] or ""))


def lab_detail_payload(lab_id, params) -> dict | None:
    try:
        org = LabOrganization.objects.get(pk=lab_id)
    except (LabOrganization.DoesNotExist, ValueError, TypeError):
        return None
    merged = dict(params)
    merged["lab_id"] = str(org.id)
    rows = lab_monitoring_rows(merged)
    summary = rows[0] if rows else {
        "id": str(org.id),
        "name": org.display_name or org.organization_name,
        "total": 0,
        "pending_acceptance": 0,
        "processing": 0,
        "completed": 0,
        "rejected": 0,
        "report_overdue": 0,
        "avg_acceptance_hours": None,
        "avg_collection_hours": None,
        "avg_report_hours": None,
        "branches": [],
    }
    orders = filtered_orders(merged)
    summary["orders"] = [serialize_list_row(order) for order in orders]
    summary["phone"] = org.primary_contact_number
    return summary


def paginate(rows: list, page: int, page_size: int) -> dict:
    total = len(rows)
    start = (page - 1) * page_size
    return {
        "count": total,
        "page": page,
        "page_size": page_size,
        "results": rows[start : start + page_size],
    }
