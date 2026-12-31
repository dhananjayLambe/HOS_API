"""Super Admin read-only routing control room aggregations."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, time, timedelta

from django.conf import settings
from django.db.models import Prefetch, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from diagnostics_engine.choices.routing import RoutingStatus
from diagnostics_engine.models.catalog import DiagnosticServiceMaster
from diagnostics_engine.models.orders import DiagnosticOrder
from diagnostics_engine.models.routing import (
    EligibleLabSnapshot,
    RoutingDecisionSnapshot,
    RoutingEvent,
    RoutingLabOrderAssignment,
    RoutingRun,
)
from labs.choices.workflow import LabAssignmentStatus
from labs.models.branch_pricing import BranchServiceArea
from labs.models.lab_auth import LabBranch, LabOrganization
from labs.models.lab_workflow import LabOrderAssignment

PENDING_RUN_STATUSES = {RoutingStatus.PENDING, RoutingStatus.RUNNING, RoutingStatus.PARTIAL}
FINISHED_RUN_STATUSES = {RoutingStatus.COMPLETED, RoutingStatus.NO_MATCH_FOUND}
ACCEPTED_LAB_STATUSES = {
    LabAssignmentStatus.ACCEPTED,
    LabAssignmentStatus.IN_PROGRESS,
    LabAssignmentStatus.COMPLETED,
}
UNKNOWN_PINCODE = "unknown"
REASON_NOT_RECORDED = "reason not recorded"

REASON_LABELS = {
    "missing_test_pricing": "No current branch price for one or more requested tests",
    "outside_service_area": "Resolved pincode or city is outside the branch service area",
    "home_collection_not_supported": "Home collection was requested and the branch or organisation does not offer it",
    "walk_in_not_supported": "Walk-in was requested and the branch does not offer it",
    "beyond_home_collection_radius": "Home collection distance is outside the allowed radius",
    "branch_inactive": "Branch is inactive or deleted",
    "org_not_orderable": "Organisation is not active for orders",
}


def _iso(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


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


def _params(params) -> dict:
    if hasattr(params, "dict"):
        return params.dict()
    return dict(params or {})


def paginate(rows: list, page: int, page_size: int) -> dict:
    total = len(rows)
    start = (page - 1) * page_size
    return {
        "count": total,
        "page": page,
        "page_size": page_size,
        "results": rows[start : start + page_size],
    }


def _pincode_key(value: str | None) -> str:
    text = (value or "").strip()
    return text or UNKNOWN_PINCODE


def _apply_period(qs, params, field="started_at"):
    start, end = period_bounds(params)
    if start is not None:
        qs = qs.filter(**{f"{field}__gte": start})
    if end is not None:
        qs = qs.filter(**{f"{field}__lt": end})
    return qs


def run_queryset():
    return RoutingRun.objects.select_related(
        "diagnostic_order",
        "diagnostic_order__lab_assignment",
        "diagnostic_order__lab_assignment__lab_branch",
        "diagnostic_order__lab_assignment__lab_branch__organization",
    ).prefetch_related(
        Prefetch(
            "assignments",
            queryset=RoutingLabOrderAssignment.objects.select_related("lab", "branch", "selected_snapshot", "selected_decision"),
        ),
        Prefetch(
            "eligible_labs",
            queryset=EligibleLabSnapshot.objects.select_related("lab", "branch").order_by("ranking_position", "distance_km"),
        ),
        Prefetch(
            "decision_snapshots",
            queryset=RoutingDecisionSnapshot.objects.select_related("eligible_lab_snapshot"),
        ),
        Prefetch("events", queryset=RoutingEvent.objects.order_by("created_at")),
    )


def filtered_runs(params):
    qs = _apply_period(run_queryset(), params)
    status_filter = (params.get("status") or "").strip().lower()
    if status_filter:
        qs = qs.filter(routing_status=status_filter)
    pincode = (params.get("pincode") or "").strip()
    if pincode == UNKNOWN_PINCODE:
        qs = qs.filter(Q(resolved_pincode__isnull=True) | Q(resolved_pincode=""))
    elif pincode:
        qs = qs.filter(resolved_pincode=pincode)
    mode = (params.get("collection_mode") or "").strip()
    if mode:
        qs = qs.filter(requested_collection_mode=mode)
    lab_id = (params.get("lab") or params.get("lab_id") or "").strip()
    if lab_id:
        qs = qs.filter(assignments__lab_id=lab_id)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(diagnostic_order__order_number__icontains=search)
            | Q(patient_name_snapshot__icontains=search)
            | Q(clinic_name_snapshot__icontains=search)
            | Q(doctor_name_snapshot__icontains=search)
            | Q(resolved_pincode__icontains=search)
        )
    return qs.distinct().order_by("-started_at")


def _winner(run: RoutingRun):
    assignments = list(run.assignments.all())
    return assignments[0] if assignments else None


def _lab_assignment(run: RoutingRun):
    order = run.diagnostic_order
    return getattr(order, "lab_assignment", None) if order is not None else None


def _lab_outcome(lab_assignment) -> str | None:
    if lab_assignment is None:
        return None
    if lab_assignment.status in ACCEPTED_LAB_STATUSES:
        return "accepted"
    if lab_assignment.status == LabAssignmentStatus.REJECTED:
        return "rejected"
    if lab_assignment.status == LabAssignmentStatus.PENDING:
        return "pending"
    return lab_assignment.status.lower() if lab_assignment.status else None


def _no_match_summary(run: RoutingRun) -> dict | None:
    summary = (run.metadata or {}).get("no_match_summary")
    return summary if isinstance(summary, dict) else None


def _reason_rows(histogram: dict | None) -> list[dict]:
    rows = []
    for code, count in sorted((histogram or {}).items(), key=lambda item: (-int(item[1] or 0), item[0])):
        rows.append(
            {
                "code": code,
                "label": REASON_LABELS.get(code, code),
                "count": int(count or 0),
            }
        )
    return rows


def _most_common_reason(histogram: dict | None) -> dict | None:
    rows = _reason_rows(histogram)
    return rows[0] if rows else None


def _inconsistencies(runs) -> dict:
    completed_without_winner = 0
    winner_without_completed = 0
    for run in runs:
        winner = _winner(run)
        if run.routing_status == RoutingStatus.COMPLETED and winner is None:
            completed_without_winner += 1
        if winner is not None and run.routing_status != RoutingStatus.COMPLETED:
            winner_without_completed += 1
    return {
        "completed_without_winner": completed_without_winner,
        "winner_without_completed": winner_without_completed,
    }


def _unstarted_orders(params):
    qs = DiagnosticOrder.objects.filter(routing_runs__isnull=True).select_related("patient_profile")
    start, end = period_bounds(params)
    if start is not None:
        qs = qs.filter(created_at__gte=start)
    if end is not None:
        qs = qs.filter(created_at__lt=end)
    return qs.distinct().order_by("-created_at")


def overview_payload(params) -> dict:
    merged = _params(params)
    merged.update({"status": "", "search": "", "pincode": "", "lab": ""})
    runs = list(filtered_runs(merged))
    unique_orders = {run.diagnostic_order_id for run in runs}
    assigned_runs = [run for run in runs if _winner(run) is not None]
    lab_pending = 0
    lab_accepted = 0
    lab_rejected = 0
    histogram = Counter()
    location_sources = Counter()
    unknown_pincode_runs = 0
    for run in runs:
        location_sources[run.resolved_location_source or "unknown"] += 1
        if not (run.resolved_pincode or "").strip():
            unknown_pincode_runs += 1
        if run.routing_status == RoutingStatus.NO_MATCH_FOUND:
            summary = _no_match_summary(run) or {}
            for code, count in (summary.get("ineligibility_reason_histogram") or {}).items():
                histogram[code] += int(count or 0)
        winner = _winner(run)
        if winner is None:
            continue
        outcome = _lab_outcome(_lab_assignment(run))
        if outcome == "pending":
            lab_pending += 1
        elif outcome == "accepted":
            lab_accepted += 1
        elif outcome == "rejected":
            lab_rejected += 1
    status_counts = Counter(run.routing_status for run in runs)
    return {
        "routing_requests": len(runs),
        "unique_orders": len(unique_orders),
        "routing_completed": status_counts[RoutingStatus.COMPLETED] + status_counts[RoutingStatus.NO_MATCH_FOUND],
        "assigned": len(assigned_runs),
        "completed_runs": status_counts[RoutingStatus.COMPLETED],
        "no_match_found": status_counts[RoutingStatus.NO_MATCH_FOUND],
        "failed": status_counts[RoutingStatus.FAILED],
        "pending": sum(status_counts[status] for status in PENDING_RUN_STATUSES),
        "assignment_pending": lab_pending,
        "lab_accepted": lab_accepted,
        "lab_rejected": lab_rejected,
        "routing_not_started": _unstarted_orders(params).count(),
        "unknown_pincode_runs": unknown_pincode_runs,
        "location_sources": dict(location_sources),
        "no_match_reason_histogram": _reason_rows(histogram),
        "data_inconsistencies": _inconsistencies(runs),
        "count_sources": {
            "routing_requests": "RoutingRun",
            "assigned": "RoutingLabOrderAssignment",
            "lab_accepted": "LabOrderAssignment",
            "lab_rejected": "LabOrderAssignment",
            "no_match_found": "RoutingRun.routing_status",
            "failed": "RoutingRun.routing_status",
        },
    }


def serialize_run_row(run: RoutingRun) -> dict:
    winner = _winner(run)
    lab_assignment = _lab_assignment(run)
    summary = _no_match_summary(run)
    histogram = (summary or {}).get("ineligibility_reason_histogram") if summary else None
    order = run.diagnostic_order
    return {
        "id": str(run.id),
        "order_id": str(order.id) if order else None,
        "order_number": order.order_number if order else None,
        "order_href": f"/super-admin-dashboard/orders/{order.id}/" if order else None,
        "patient_name": run.patient_name_snapshot,
        "patient_phone": mask_phone(run.patient_phone_snapshot),
        "clinic_name": run.clinic_name_snapshot,
        "doctor_name": run.doctor_name_snapshot,
        "started_at": _iso(run.started_at),
        "completed_at": _iso(run.completed_at),
        "failed_at": _iso(run.failed_at),
        "routing_status": run.routing_status,
        "order_routing_status": order.routing_status if order else None,
        "resolved_pincode": run.resolved_pincode,
        "resolved_location_source": run.resolved_location_source,
        "requested_collection_mode": run.requested_collection_mode,
        "routing_strategy": run.routing_strategy,
        "routing_engine_version": run.routing_engine_version,
        "routing_trigger_source": run.routing_trigger_source,
        "selected_lab_id": str(winner.lab_id) if winner else None,
        "selected_lab_name": winner.lab.display_name or winner.lab.organization_name if winner else None,
        "selected_branch_id": str(winner.branch_id) if winner else None,
        "selected_branch_name": winner.branch.branch_name if winner else None,
        "routing_assignment_status": winner.assignment_status if winner else None,
        "lab_assignment_status": lab_assignment.status if lab_assignment else None,
        "lab_outcome": _lab_outcome(lab_assignment),
        "lab_rejection_reason": lab_assignment.rejection_reason if lab_assignment else None,
        "error_message": run.error_message or None,
        "no_match_reasons": _reason_rows(histogram) if run.routing_status == RoutingStatus.NO_MATCH_FOUND else [],
        "primary_no_match_reason": _most_common_reason(histogram) if run.routing_status == RoutingStatus.NO_MATCH_FOUND else None,
        "reason_status": (
            "recorded"
            if run.routing_status != RoutingStatus.NO_MATCH_FOUND or summary
            else REASON_NOT_RECORDED
        ),
    }


def _service_names(service_ids: list[str]) -> dict[str, str]:
    if not service_ids:
        return {}
    rows = DiagnosticServiceMaster.objects.filter(pk__in=service_ids).values("id", "name", "code")
    return {str(row["id"]): row["name"] or row["code"] for row in rows}


def _missing_tests(snapshot: EligibleLabSnapshot) -> list[dict]:
    raw = snapshot.missing_tests_snapshot or []
    service_ids = [str(item.get("service_id")) for item in raw if isinstance(item, dict) and item.get("service_id")]
    names = _service_names(service_ids)
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            rows.append({"service_id": None, "code": str(item), "name": None})
            continue
        service_id = str(item.get("service_id") or "") or None
        rows.append(
            {
                "service_id": service_id,
                "code": item.get("code"),
                "name": names.get(service_id) if service_id else None,
            }
        )
    return rows


def _branch_coverage(branch: LabBranch, pincode: str | None) -> dict:
    areas = list(
        BranchServiceArea.objects.filter(branch=branch, is_active=True, is_deleted=False).only("pincode", "city", "state")
    )
    if not areas:
        return {
            "coverage_type": "default_allow",
            "explicit_pincode_match": False,
            "service_area_count": 0,
        }
    normalized = (pincode or "").strip()
    matched = any((area.pincode or "").strip() == normalized for area in areas) if normalized else False
    return {
        "coverage_type": "explicit",
        "explicit_pincode_match": matched,
        "service_area_count": len(areas),
    }


def _serialize_snapshot(snapshot: EligibleLabSnapshot, decision: RoutingDecisionSnapshot | None, pincode: str | None) -> dict:
    reasons = list((snapshot.metadata or {}).get("ineligibility_reasons") or [])
    coverage = _branch_coverage(snapshot.branch, pincode)
    return {
        "id": str(snapshot.id),
        "lab_id": str(snapshot.lab_id),
        "lab_name": snapshot.lab.display_name or snapshot.lab.organization_name,
        "branch_id": str(snapshot.branch_id),
        "branch_name": snapshot.branch.branch_name,
        "branch_code": snapshot.branch.branch_code,
        "is_eligible": snapshot.is_eligible,
        "ranking_position": snapshot.ranking_position,
        "estimated_price": str(snapshot.estimated_price) if snapshot.estimated_price is not None else None,
        "estimated_tat_hours": snapshot.estimated_tat_hours,
        "distance_km": str(snapshot.distance_km) if snapshot.distance_km is not None else None,
        "supports_home_collection": snapshot.supports_home_collection,
        "supports_all_tests": snapshot.supports_all_tests,
        "distance_source": snapshot.distance_source,
        "ineligibility_reasons": [
            {"code": code, "label": REASON_LABELS.get(code, code)} for code in reasons
        ],
        "missing_tests": _missing_tests(snapshot),
        "coverage": coverage,
        "decision": None
        if decision is None
        else {
            "recommendation_label": decision.recommendation_label,
            "recommendation_labels": decision.recommendation_labels,
            "recommendation_confidence": decision.recommendation_confidence,
            "distance_score": str(decision.distance_score),
            "price_score": str(decision.price_score),
            "tat_score": str(decision.tat_score),
            "quality_score": str(decision.quality_score),
            "partner_score": str(decision.partner_score),
            "final_score": str(decision.final_score),
            "decision_reason": decision.decision_reason,
        },
    }


def get_run(run_id):
    try:
        return run_queryset().get(pk=run_id)
    except (RoutingRun.DoesNotExist, ValueError, TypeError):
        return None


def run_detail_payload(run: RoutingRun) -> dict:
    decisions = {item.eligible_lab_snapshot_id: item for item in run.decision_snapshots.all()}
    eligible = []
    rejected = []
    for snapshot in run.eligible_labs.all():
        row = _serialize_snapshot(snapshot, decisions.get(snapshot.id), run.resolved_pincode)
        if snapshot.is_eligible:
            eligible.append(row)
        else:
            rejected.append(row)
    eligible.sort(key=lambda item: (item["ranking_position"] is None, item["ranking_position"] or 0))
    summary = _no_match_summary(run)
    persisted = len(rejected)
    rejected_count = int((summary or {}).get("rejected_branch_count") or persisted)
    cap = int(getattr(settings, "DIAGNOSTIC_ROUTING_MAX_REJECT_SNAPSHOTS", 50))
    winner = _winner(run)
    lab_assignment = _lab_assignment(run)
    payload = serialize_run_row(run)
    payload.update(
        {
            "retry_count": run.retry_count,
            "error_message": run.error_message or (REASON_NOT_RECORDED if run.routing_status == RoutingStatus.FAILED else None),
            "no_match_summary": summary,
            "evaluated_branch_count": (summary or {}).get("evaluated_branch_count"),
            "rejected_branch_count": (summary or {}).get("rejected_branch_count"),
            "reject_snapshots_persisted": (summary or {}).get("reject_snapshots_persisted", persisted),
            "reject_samples_capped": bool(summary) and persisted < rejected_count,
            "reject_sample_cap": cap,
            "eligible_labs": eligible,
            "rejected_labs": rejected,
            "successful_run_rejects_recorded": run.routing_status != RoutingStatus.COMPLETED or bool(rejected),
            "winner": None
            if winner is None
            else {
                "id": str(winner.id),
                "lab_id": str(winner.lab_id),
                "lab_name": winner.lab.display_name or winner.lab.organization_name,
                "branch_id": str(winner.branch_id),
                "branch_name": winner.branch.branch_name,
                "assignment_status": winner.assignment_status,
                "assignment_type": winner.assignment_type,
                "assignment_reason": winner.assignment_reason,
                "assigned_at": _iso(winner.assigned_at),
            },
            "lab_assignment": None
            if lab_assignment is None
            else {
                "id": str(lab_assignment.id),
                "status": lab_assignment.status,
                "outcome": _lab_outcome(lab_assignment),
                "assigned_at": _iso(lab_assignment.assigned_at),
                "accepted_at": _iso(lab_assignment.accepted_at),
                "rejected_at": _iso(lab_assignment.rejected_at),
                "rejection_reason": lab_assignment.rejection_reason,
                "branch_id": str(lab_assignment.lab_branch_id),
                "branch_name": lab_assignment.lab_branch.branch_name,
            },
            "events": [
                {
                    "id": str(event.id),
                    "event_type": event.event_type,
                    "source": event.source,
                    "created_at": _iso(event.created_at),
                    "metadata": event.metadata or {},
                }
                for event in run.events.all()
            ],
            "automatic_reroute": False,
        }
    )
    if run.routing_status == RoutingStatus.NO_MATCH_FOUND and not summary and not rejected:
        payload["reason_status"] = REASON_NOT_RECORDED
    return payload


def _place_for_pincode(pincode: str, runs: list[RoutingRun]) -> dict:
    if pincode == UNKNOWN_PINCODE:
        return {"city": None, "state": None, "place_source": None}
    area = (
        BranchServiceArea.objects.filter(pincode=pincode, is_active=True, is_deleted=False)
        .exclude(Q(city__isnull=True) | Q(city=""))
        .order_by("city")
        .first()
    )
    if area is not None:
        return {"city": area.city, "state": area.state, "place_source": "branch_service_area"}
    for run in runs:
        winner = _winner(run)
        branch = winner.branch if winner is not None else None
        address = getattr(branch, "address", None) if branch is not None else None
        if address is not None and (address.city or address.state):
            return {"city": address.city, "state": address.state, "place_source": "selected_branch_address"}
    return {"city": None, "state": None, "place_source": None}


def pincode_rows(params) -> list[dict]:
    runs = list(filtered_runs({**params, "pincode": params.get("pincode") or ""}))
    grouped: dict[str, list[RoutingRun]] = defaultdict(list)
    for run in runs:
        grouped[_pincode_key(run.resolved_pincode)].append(run)
    rows = []
    for pincode, items in grouped.items():
        status_counts = Counter(run.routing_status for run in items)
        sources = Counter(run.resolved_location_source or "unknown" for run in items)
        histogram = Counter()
        for run in items:
            if run.routing_status != RoutingStatus.NO_MATCH_FOUND:
                continue
            summary = _no_match_summary(run) or {}
            for code, count in (summary.get("ineligibility_reason_histogram") or {}).items():
                histogram[code] += int(count or 0)
        place = _place_for_pincode(pincode, items)
        rows.append(
            {
                "pincode": pincode,
                "city": place["city"],
                "state": place["state"],
                "place_source": place["place_source"],
                "routing_requests": len(items),
                "assigned": sum(1 for run in items if _winner(run) is not None),
                "no_match_found": status_counts[RoutingStatus.NO_MATCH_FOUND],
                "failed": status_counts[RoutingStatus.FAILED],
                "location_sources": dict(sources),
                "no_match_reason_histogram": _reason_rows(histogram),
            }
        )
    rows.sort(key=lambda item: (-item["routing_requests"], item["pincode"]))
    return rows


def _routable_branches():
    return LabBranch.objects.filter(
        is_active=True,
        is_deleted=False,
        organization__is_active_for_orders=True,
        organization__is_deleted=False,
    ).select_related("organization", "address")


def pincode_detail_payload(code: str, params) -> dict | None:
    pincode = (code or "").strip()
    if not pincode:
        return None
    merged = {**params, "pincode": pincode}
    runs = list(filtered_runs(merged))
    if not runs and pincode != UNKNOWN_PINCODE:
        # Still return coverage even if this period has no runs.
        pass
    rows = [row for row in pincode_rows(merged) if row["pincode"] == pincode]
    summary = rows[0] if rows else {
        "pincode": pincode,
        "city": None,
        "state": None,
        "place_source": None,
        "routing_requests": 0,
        "assigned": 0,
        "no_match_found": 0,
        "failed": 0,
        "location_sources": {},
        "no_match_reason_histogram": [],
    }
    if pincode != UNKNOWN_PINCODE:
        place = _place_for_pincode(pincode, runs)
        summary.update(place)
    explicit = []
    default_allow = []
    if pincode != UNKNOWN_PINCODE:
        explicit_ids = set(
            BranchServiceArea.objects.filter(
                pincode=pincode, is_active=True, is_deleted=False
            ).values_list("branch_id", flat=True)
        )
        area_branch_ids = set(
            BranchServiceArea.objects.filter(is_active=True, is_deleted=False).values_list("branch_id", flat=True)
        )
        for branch in _routable_branches():
            row = {
                "branch_id": str(branch.id),
                "branch_name": branch.branch_name,
                "branch_code": branch.branch_code,
                "lab_id": str(branch.organization_id),
                "lab_name": branch.organization.display_name or branch.organization.organization_name,
            }
            if branch.id in explicit_ids:
                explicit.append({**row, "coverage_type": "explicit"})
            elif branch.id not in area_branch_ids:
                default_allow.append({**row, "coverage_type": "default_allow"})
    appearances = Counter()
    eligible_appearances = Counter()
    rejected_appearances = Counter()
    snapshot_qs = EligibleLabSnapshot.objects.filter(routing_run__in=[run.id for run in runs]).select_related("lab", "branch")
    for snapshot in snapshot_qs:
        key = (str(snapshot.lab_id), str(snapshot.branch_id), snapshot.lab.display_name or snapshot.lab.organization_name, snapshot.branch.branch_name)
        appearances[key] += 1
        if snapshot.is_eligible:
            eligible_appearances[key] += 1
        else:
            rejected_appearances[key] += 1
    historical = []
    for key, count in appearances.items():
        historical.append(
            {
                "lab_id": key[0],
                "branch_id": key[1],
                "lab_name": key[2],
                "branch_name": key[3],
                "appearances": count,
                "eligible_appearances": eligible_appearances[key],
                "rejected_appearances": rejected_appearances[key],
            }
        )
    historical.sort(key=lambda item: (-item["appearances"], item["branch_name"] or ""))
    summary.update(
        {
            "explicit_coverage": explicit,
            "default_allow_branches": default_allow,
            "historical_snapshots": historical,
            "runs": [serialize_run_row(run) for run in runs],
            "coverage_note": "Coverage is classified per routing run, requested tests, and collection mode. A pincode is not permanently serviceable.",
        }
    )
    return summary


def lab_rows(params) -> list[dict]:
    runs = list(filtered_runs(params))
    run_ids = [run.id for run in runs]
    stats: dict[str, dict] = {}

    def bucket(lab: LabOrganization) -> dict:
        key = str(lab.id)
        if key not in stats:
            stats[key] = {
                "id": key,
                "name": lab.display_name or lab.organization_name,
                "considered": 0,
                "eligible": 0,
                "rejected_samples": 0,
                "selected": 0,
                "lab_accepted": 0,
                "lab_rejected": 0,
                "lab_pending": 0,
                "branches": {},
            }
        return stats[key]

    snapshots = EligibleLabSnapshot.objects.filter(routing_run_id__in=run_ids).select_related("lab", "branch")
    for snapshot in snapshots:
        row = bucket(snapshot.lab)
        row["considered"] += 1
        if snapshot.is_eligible:
            row["eligible"] += 1
        else:
            row["rejected_samples"] += 1
        branch_key = str(snapshot.branch_id)
        branch = row["branches"].setdefault(
            branch_key,
            {
                "id": branch_key,
                "name": snapshot.branch.branch_name,
                "code": snapshot.branch.branch_code,
                "considered": 0,
                "eligible": 0,
                "rejected_samples": 0,
                "selected": 0,
            },
        )
        branch["considered"] += 1
        if snapshot.is_eligible:
            branch["eligible"] += 1
        else:
            branch["rejected_samples"] += 1

    for run in runs:
        winner = _winner(run)
        if winner is None:
            continue
        row = bucket(winner.lab)
        row["selected"] += 1
        branch = row["branches"].setdefault(
            str(winner.branch_id),
            {
                "id": str(winner.branch_id),
                "name": winner.branch.branch_name,
                "code": winner.branch.branch_code,
                "considered": 0,
                "eligible": 0,
                "rejected_samples": 0,
                "selected": 0,
            },
        )
        branch["selected"] += 1
        outcome = _lab_outcome(_lab_assignment(run))
        if outcome == "accepted":
            row["lab_accepted"] += 1
        elif outcome == "rejected":
            row["lab_rejected"] += 1
        elif outcome == "pending":
            row["lab_pending"] += 1

    rows = []
    for item in stats.values():
        item["branches"] = sorted(item["branches"].values(), key=lambda branch: branch["name"] or "")
        rows.append(item)
    rows.sort(key=lambda item: (-item["selected"], item["name"] or ""))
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
        "considered": 0,
        "eligible": 0,
        "rejected_samples": 0,
        "selected": 0,
        "lab_accepted": 0,
        "lab_rejected": 0,
        "lab_pending": 0,
        "branches": [],
    }
    selected_runs = [run for run in filtered_runs(params) if _winner(run) is not None and str(_winner(run).lab_id) == str(lab.id)]
    payload["runs"] = [serialize_run_row(run) for run in selected_runs]
    return payload


def _unstarted_row(order: DiagnosticOrder) -> dict:
    profile = order.patient_profile
    phone = None
    if profile and getattr(profile, "account", None) and getattr(profile.account, "user", None):
        phone = profile.account.user.username
    return {
        "order_id": str(order.id),
        "order_number": order.order_number,
        "order_href": f"/super-admin-dashboard/orders/{order.id}/",
        "created_at": _iso(order.created_at),
        "patient_name": profile.get_full_name() if profile else None,
        "patient_phone": mask_phone(phone),
        "collection_mode": order.sample_collection_mode,
        "order_routing_status": order.routing_status,
        "reason": "Routing has not started for this order.",
    }


def exceptions_payload(params) -> dict:
    runs = list(filtered_runs(params))
    queues = {
        "no_match_found": [],
        "routing_failed": [],
        "routing_pending": [],
        "lab_rejected": [],
        "missing_pincode": [],
        "data_inconsistency": [],
        "routing_not_started": [],
    }
    for run in runs:
        row = serialize_run_row(run)
        if run.routing_status == RoutingStatus.NO_MATCH_FOUND:
            queues["no_match_found"].append(row)
        if run.routing_status == RoutingStatus.FAILED:
            if not row["error_message"]:
                row["error_message"] = REASON_NOT_RECORDED
            queues["routing_failed"].append(row)
        if run.routing_status in PENDING_RUN_STATUSES:
            queues["routing_pending"].append(row)
        if row["lab_outcome"] == "rejected":
            row = {**row, "automatic_reroute": False, "reroute_note": "Lab rejected the assignment. Automatic reroute is not implemented."}
            queues["lab_rejected"].append(row)
        if not (run.resolved_pincode or "").strip():
            queues["missing_pincode"].append(row)
        winner = _winner(run)
        if (run.routing_status == RoutingStatus.COMPLETED and winner is None) or (
            winner is not None and run.routing_status != RoutingStatus.COMPLETED
        ):
            queues["data_inconsistency"].append(row)
    unstarted = DiagnosticOrder.objects.filter(routing_runs__isnull=True).select_related(
        "patient_profile",
        "patient_profile__account",
        "patient_profile__account__user",
    )
    start, end = period_bounds(params)
    if start is not None:
        unstarted = unstarted.filter(created_at__gte=start)
    if end is not None:
        unstarted = unstarted.filter(created_at__lt=end)
    queues["routing_not_started"] = [_unstarted_row(order) for order in unstarted.order_by("-created_at")]
    queue = (params.get("queue") or "").strip()
    payload = {
        "queues": {key: len(value) for key, value in queues.items()},
        "automatic_reroute": False,
    }
    if queue:
        payload["queue"] = queue
        payload["results"] = queues.get(queue, [])
    else:
        payload["results"] = []
        for key, rows in queues.items():
            payload[key] = rows
    return payload
