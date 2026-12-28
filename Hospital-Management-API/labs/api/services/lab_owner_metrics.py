"""Monthly Revenue metrics. Summary and drill-down share this module.

Month window is assignments received in the selected Asia/Kolkata calendar month.
Lab payout, business value, and platform fee use the same completed billable items.
Completion is the current report state, so a later report can change an earlier month.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from django.db.models import Prefetch

from diagnostics_engine.domain.reports.active_report import get_active_report_for_line
from diagnostics_engine.models.choices import OrderLineType, OrderStatus, OrderTestLineStatus, ReportLifecycleStatus
from diagnostics_engine.models.orders import DiagnosticOrderItem, DiagnosticOrderTestLine
from labs.choices.workflow import LabAssignmentStatus
from labs.models import LabBranch, LabOrderAssignment, LabUser

KOLKATA = ZoneInfo("Asia/Kolkata")
MONEY = Decimal("0.01")
COLLECTED_AMOUNT_NOTE = "Patient payment collection data is not currently available."
BILLABLE_REPORT_STATUSES = {ReportLifecycleStatus.READY, ReportLifecycleStatus.DELIVERED}
ACCEPTED_ASSIGNMENT_STATUSES = {
    LabAssignmentStatus.ACCEPTED,
    LabAssignmentStatus.IN_PROGRESS,
    LabAssignmentStatus.COMPLETED,
}


class OwnerMetricsError(ValueError):
    def __init__(self, message: str, *, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def money(value) -> Decimal:
    return Decimal(str(value or "0")).quantize(MONEY)


def money_text(value: Decimal) -> str:
    return f"{money(value):.2f}"


def parse_month(raw: str | None) -> tuple[int, int]:
    text = (raw or "").strip()
    if not text:
        local = datetime.now(KOLKATA)
        return local.year, local.month
    try:
        parsed = datetime.strptime(text, "%Y-%m")
    except ValueError as exc:
        raise OwnerMetricsError("month must be YYYY-MM.") from exc
    return parsed.year, parsed.month


def month_window(year: int, month: int) -> tuple[datetime, datetime]:
    start = datetime(year, month, 1, tzinfo=KOLKATA)
    if month == 12:
        end = datetime(year + 1, 1, 1, tzinfo=KOLKATA)
    else:
        end = datetime(year, month + 1, 1, tzinfo=KOLKATA)
    return start, end


def accessible_branches(lab_user: LabUser):
    qs = LabBranch.objects.filter(organization_id=lab_user.organization_id, is_deleted=False)
    if lab_user.is_primary_admin:
        return qs.order_by("branch_name")
    return qs.filter(lab_users__user_id=lab_user.user_id).distinct().order_by("branch_name")


def resolve_branch_ids(lab_user: LabUser, branch_id: str | None) -> tuple[list[UUID], str]:
    branches = list(accessible_branches(lab_user))
    allowed = {branch.id for branch in branches}
    raw = (branch_id or "").strip()
    if raw in {"", "session"}:
        if lab_user.branch_id not in allowed:
            raise OwnerMetricsError("This branch is outside your lab access.", status_code=403)
        return [lab_user.branch_id], str(lab_user.branch_id)
    if raw == "all":
        if not lab_user.is_primary_admin:
            raise OwnerMetricsError("All branches is available to the primary admin.", status_code=403)
        if not branches:
            raise OwnerMetricsError("No branches are available for this lab user.", status_code=403)
        return [branch.id for branch in branches], "all"
    try:
        selected = UUID(raw)
    except ValueError as exc:
        raise OwnerMetricsError("branch_id must be a branch UUID or all.") from exc
    if selected not in allowed:
        raise OwnerMetricsError("This branch is outside your lab access.", status_code=403)
    return [selected], str(selected)


def _assignments(branch_ids: list[UUID], start: datetime, end: datetime):
    items = DiagnosticOrderItem.objects.filter(deleted_at__isnull=True).prefetch_related(
        Prefetch("test_lines", queryset=DiagnosticOrderTestLine.objects.all())
    )
    return (
        LabOrderAssignment.objects.filter(
            is_deleted=False,
            lab_branch_id__in=branch_ids,
            assigned_at__gte=start,
            assigned_at__lt=end,
        )
        .select_related("diagnostic_order", "diagnostic_order__patient_profile", "lab_branch")
        .prefetch_related(Prefetch("diagnostic_order__items", queryset=items))
        .order_by("-assigned_at")
    )


def _line_is_billable(line) -> bool:
    if line.status == OrderTestLineStatus.CANCELLED:
        return False
    report = get_active_report_for_line(line)
    return report is not None and report.status in BILLABLE_REPORT_STATUSES


def _item_billable(item) -> tuple[bool, int]:
    lines = list(item.test_lines.all())
    active = [line for line in lines if line.status != OrderTestLineStatus.CANCELLED]
    billable_count = sum(1 for line in active if _line_is_billable(line))
    if item.line_type == OrderLineType.PACKAGE:
        return bool(active) and billable_count == len(active), billable_count
    return billable_count > 0, billable_count


def _patient_name(order) -> str:
    profile = getattr(order, "patient_profile", None)
    if profile is None:
        return ""
    return profile.get_full_name().strip()


def evaluate(assignments) -> dict:
    lab_payout = Decimal("0.00")
    business_value = Decimal("0.00")
    platform_fee = Decimal("0.00")
    orders_received = orders_accepted = orders_completed = 0
    orders_rejected = orders_cancelled = orders_partial = 0
    tests_completed_lines = 0
    tests_booked = tests_cancelled = tests_rejected = 0
    test_rows = []
    order_rows = []
    by_name: dict[str, dict] = {}

    for assignment in assignments:
        order = assignment.diagnostic_order
        orders_received += 1
        rejected = assignment.status == LabAssignmentStatus.REJECTED
        cancelled = assignment.status == LabAssignmentStatus.CANCELLED or order.status == OrderStatus.CANCELLED
        if rejected:
            orders_rejected += 1
        if cancelled:
            orders_cancelled += 1
        accepted = (
            not rejected
            and not cancelled
            and (assignment.accepted_at is not None or assignment.status in ACCEPTED_ASSIGNMENT_STATUSES)
        )
        if accepted:
            orders_accepted += 1
        if order.status == OrderStatus.COMPLETED and not rejected and not cancelled:
            orders_completed += 1
        if order.status == OrderStatus.PARTIAL and not rejected and not cancelled:
            orders_partial += 1

        order_payout = Decimal("0.00")
        order_value = Decimal("0.00")
        order_fee = Decimal("0.00")
        order_tests = 0
        names = []
        for item in order.items.all():
            billable, line_count = _item_billable(item)
            if rejected or cancelled:
                billable = False
                line_count = 0
            item_cancelled = cancelled or item.status == "cancelled"
            payout = money(item.lab_payout_snapshot) if billable else Decimal("0.00")
            selling = money(item.price_snapshot) if billable else Decimal("0.00")
            fee = money(item.platform_earning_snapshot) if billable else Decimal("0.00")
            tests_booked += 1
            if rejected:
                tests_rejected += 1
            elif item_cancelled:
                tests_cancelled += 1
            tests_completed_lines += line_count
            order_tests += line_count
            order_payout += payout
            order_value += selling
            order_fee += fee
            names.append(item.name_snapshot)
            bucket = by_name.setdefault(
                item.name_snapshot,
                {"name": item.name_snapshot, "booked": 0, "completed": 0, "cancelled": 0, "rejected": 0, "lab_payout": Decimal("0.00"), "business_value": Decimal("0.00"), "platform_fee": Decimal("0.00")},
            )
            bucket["booked"] += 1
            bucket["completed"] += 1 if billable else 0
            bucket["rejected"] += 1 if rejected else 0
            bucket["cancelled"] += 1 if item_cancelled and not rejected else 0
            bucket["lab_payout"] += payout
            bucket["business_value"] += selling
            bucket["platform_fee"] += fee
            test_rows.append(
                {
                    "name": item.name_snapshot,
                    "line_type": item.line_type,
                    "order_number": order.order_number,
                    "assignment_id": str(assignment.id),
                    "patient_name": _patient_name(order),
                    "order_date": assignment.assigned_at.astimezone(KOLKATA).date().isoformat(),
                    "branch_name": assignment.lab_branch.branch_name,
                    "booked": True,
                    "completed": billable,
                    "cancelled": item_cancelled and not rejected,
                    "rejected": rejected,
                    "selling_price": money_text(selling),
                    "lab_payout": money_text(payout),
                    "platform_fee": money_text(fee),
                }
            )
        lab_payout += order_payout
        business_value += order_value
        platform_fee += order_fee
        order_rows.append(
            {
                "order_number": order.order_number,
                "assignment_id": str(assignment.id),
                "patient_name": _patient_name(order),
                "order_date": assignment.assigned_at.astimezone(KOLKATA).date().isoformat(),
                "branch_name": assignment.lab_branch.branch_name,
                "tests": names,
                "tests_completed": order_tests,
                "assignment_status": assignment.status,
                "order_status": order.status,
                "selling_price": money_text(order_value),
                "lab_payout": money_text(order_payout),
                "platform_fee": money_text(order_fee),
                "completed": order.status == OrderStatus.COMPLETED and not rejected and not cancelled,
            }
        )

    def ranked(key):
        rows = sorted(by_name.values(), key=lambda row: (-row[key], row["name"]))
        return [
            {
                "name": row["name"],
                "booked": row["booked"],
                "completed": row["completed"],
                "cancelled": row["cancelled"],
                "rejected": row["rejected"],
                "lab_payout": money_text(row["lab_payout"]),
                "business_value": money_text(row["business_value"]),
                "platform_fee": money_text(row["platform_fee"]),
            }
            for row in rows
        ]

    return {
        "lab_payout": money(lab_payout),
        "business_value": money(business_value),
        "platform_fee": money(platform_fee),
        "orders_received": orders_received,
        "orders_accepted": orders_accepted,
        "orders_completed": orders_completed,
        "tests_completed": tests_completed_lines,
        "orders_rejected": orders_rejected,
        "orders_cancelled": orders_cancelled,
        "orders_partially_completed": orders_partial,
        "tests_booked": tests_booked,
        "tests_cancelled": tests_cancelled,
        "tests_rejected": tests_rejected,
        "top_tests_by_quantity": ranked("booked"),
        "top_tests_by_payout": ranked("lab_payout"),
        "test_rows": test_rows,
        "order_rows": order_rows,
    }


def _scope(lab_user: LabUser, *, month: str | None, branch_id: str | None):
    year, month_number = parse_month(month)
    start, end = month_window(year, month_number)
    branch_ids, selected = resolve_branch_ids(lab_user, branch_id)
    metrics = evaluate(_assignments(branch_ids, start, end))
    return year, month_number, selected, metrics


def build_owner_summary(lab_user: LabUser, *, month: str | None, branch_id: str | None) -> dict:
    year, month_number, selected, metrics = _scope(lab_user, month=month, branch_id=branch_id)
    return {
        "month": f"{year:04d}-{month_number:02d}",
        "month_rule": (
            "Counts assignments received in this Asia/Kolkata month. "
            "Lab payout uses the current report state, so a later completion can change this month."
        ),
        "branch_id": selected,
        "branches": [{"id": str(branch.id), "name": branch.branch_name} for branch in accessible_branches(lab_user)],
        "lab_payout": money_text(metrics["lab_payout"]),
        "business_value": money_text(metrics["business_value"]),
        "platform_fee": money_text(metrics["platform_fee"]),
        "collected_amount": None,
        "collected_amount_note": COLLECTED_AMOUNT_NOTE,
        "orders_received": metrics["orders_received"],
        "orders_accepted": metrics["orders_accepted"],
        "orders_completed": metrics["orders_completed"],
        "tests_completed": metrics["tests_completed"],
        "orders_rejected": metrics["orders_rejected"],
        "orders_cancelled": metrics["orders_cancelled"],
        "orders_partially_completed": metrics["orders_partially_completed"],
        "tests_booked": metrics["tests_booked"],
        "tests_cancelled": metrics["tests_cancelled"],
        "tests_rejected": metrics["tests_rejected"],
        "top_tests_by_quantity": metrics["top_tests_by_quantity"],
        "top_tests_by_payout": metrics["top_tests_by_payout"],
    }


def build_owner_business(lab_user: LabUser, *, month: str | None, branch_id: str | None, group: str | None) -> dict:
    grouping = (group or "test").strip().lower()
    if grouping not in {"test", "order"}:
        raise OwnerMetricsError("group must be test or order.")
    year, month_number, selected, metrics = _scope(lab_user, month=month, branch_id=branch_id)
    return {
        "month": f"{year:04d}-{month_number:02d}",
        "branch_id": selected,
        "group": grouping,
        "lab_payout": money_text(metrics["lab_payout"]),
        "business_value": money_text(metrics["business_value"]),
        "platform_fee": money_text(metrics["platform_fee"]),
        "collected_amount": None,
        "collected_amount_note": COLLECTED_AMOUNT_NOTE,
        "rows": metrics["test_rows"] if grouping == "test" else metrics["order_rows"],
    }
