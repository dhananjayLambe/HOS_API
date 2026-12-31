"""Super Admin read-only doctor performance aggregation."""

from __future__ import annotations

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db.models import Count, Exists, F, OuterRef, Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.dateparse import parse_date

from appointments.models import Appointment
from consultations_core.models.encounter import ClinicalEncounter
from consultations_core.models.investigation import InvestigationItem, InvestigationSource, InvestigationStatus
from consultations_core.models.prescription import Prescription, PrescriptionLine, PrescriptionStatus
from diagnostics_engine.models.choices import OrderStatus, OrderTestLineStatus
from diagnostics_engine.models.orders import DiagnosticOrder, DiagnosticOrderItem, DiagnosticOrderTestLine
from doctor.models import doctor as Doctor
from reports.selectors.appointment_report_selectors import ENCOUNTER_TERMINAL_COMPLETED_STATUSES

NOT_RECORDED = "Not recorded"
DEFAULT_PERIOD = "this_month"
ELIGIBLE_CONVERSION_SOURCES = (InvestigationSource.CATALOG, InvestigationSource.PACKAGE)
CANCELLED_NO_SHOW_ENCOUNTER = ("cancelled", "no_show")
CANCELLED_NO_SHOW_APPOINTMENT = ("cancelled", "no_show")

METRIC_DEFINITIONS = {
    "completed_consultations": (
        "Completed OPD consultations count ClinicalEncounter rows whose status is "
        "consultation_completed, closed, or completed. The completion day is "
        "Coalesce(closed_at, consultation_end_time, completed_at, updated_at) in Django TIME_ZONE. "
        "A linked appointment is not counted again. Standalone walk-ins are included. "
        "Appointment in_consultation is not a completed visit."
    ),
    "tests_prescribed": (
        "Diagnostic tests prescribed count non-deleted InvestigationItem rows. "
        "Catalog, package, and custom items are included. Package rows stay at investigation grain "
        "and are not expanded into test lines."
    ),
    "orders_generated": (
        "Diagnostic orders generated count DiagnosticOrder rows with source=emr. "
        "This is platform activity and is separate from prescribed investigations."
    ),
    "test_lines": (
        "Individual test lines count DiagnosticOrderTestLine rows on EMR orders. "
        "A package order can expand into several test lines. Test lines are not the conversion grain."
    ),
    "tests_completed": (
        "Tests completed by labs count DiagnosticOrderTestLine rows with status=completed on EMR orders. "
        "Order completed, investigation completed, and LabOrderTestExecution are not used. "
        "The period uses order.created_at because test lines have no completed_at."
    ),
    "rupees": (
        "Selling value sums non-deleted DiagnosticOrderItem.price_snapshot on non-cancelled EMR orders. "
        "DiagnosticOrder.final_amount is not used. Completed selling value sums items whose every test line "
        "is completed, at item grain so a package is not multiplied by expanded lines. Doctor earning, "
        "lab payout, and platform earning sum the matching item snapshots, including recorded zeros."
    ),
    "conversion": (
        "Conversion uses eligible catalog and package InvestigationItem rows that are not deleted "
        "and not cancelled. Custom investigations are excluded. A row converts only when "
        "diagnostic_order_item points at a non-deleted item on a non-cancelled order. "
        "If the denominator is 0, conversion is null."
    ),
    "medicines": (
        "Medicines prescribed count PrescriptionLine rows with deleted_at null on prescriptions "
        "that are is_active=True and status=finalized. Cancelled prescriptions are excluded by status."
    ),
    "active_days": (
        "Active days are distinct local dates in Django TIME_ZONE with a completed encounter, "
        "finalized prescription, investigation, or EMR order."
    ),
    "last_activity": (
        "Last activity is the latest stored timestamp among completed encounters, finalized "
        "prescriptions, investigations, and EMR orders, rendered in Django TIME_ZONE."
    ),
}

DATE_FIELDS = {
    "completed_consultations": "Coalesce(closed_at, consultation_end_time, completed_at, updated_at)",
    "cancelled_no_show_encounters": "cancelled_at, else completion timestamp",
    "appointments_without_encounter": "appointment_date",
    "investigations": "created_at",
    "orders": "created_at",
    "test_lines": "order.created_at",
    "tests_completed": "order.created_at",
    "rupees": "order.created_at",
    "prescriptions": "finalized_at, else created_at",
}

COUNT_SOURCES = {
    "completed_consultations": "ClinicalEncounter terminal statuses",
    "tests_prescribed": "InvestigationItem is_deleted=False",
    "orders_generated": "DiagnosticOrder source=emr",
    "test_lines": "DiagnosticOrderTestLine on EMR orders",
    "tests_completed": "DiagnosticOrderTestLine status=completed on EMR orders",
    "rupees": "DiagnosticOrderItem price and earning snapshots",
    "medicines_prescribed": "PrescriptionLine on finalized active prescriptions",
    "conversion": "catalog and package InvestigationItem rows linked to a live order item",
}

UNAVAILABLE = [
    "Doctor login frequency cannot be calculated from current Super Admin data.",
    "InvestigationStatus.ordered is never written and is not used for conversion.",
    "Custom-investigation conversion is not calculated.",
    "Appointment in_consultation is not treated as a completed visit.",
]


def _tz():
    return timezone.get_current_timezone()


def _recorded_datetime(value):
    if value is None:
        return NOT_RECORDED
    local = timezone.localtime(value, _tz()) if timezone.is_aware(value) else value
    return local.isoformat()


def _as_params(params):
    if hasattr(params, "dict"):
        return params.dict()
    return dict(params or {})


def period_dates(params):
    params = _as_params(params)
    period = (params.get("period") or "").strip().lower() or DEFAULT_PERIOD
    today = timezone.localdate()
    if period == "today":
        return period, today, today
    if period == "yesterday":
        day = today - timedelta(days=1)
        return period, day, day
    if period in {"last_7_days", "last7"}:
        return "last_7_days", today - timedelta(days=6), today
    if period in {"last_30_days", "last30"}:
        return "last_30_days", today - timedelta(days=29), today
    if period in {"month", "this_month"}:
        return "this_month", today.replace(day=1), today
    if period in {"last_month", "previous_month"}:
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        return "previous_month", last_prev.replace(day=1), last_prev
    if period == "custom":
        return (
            period,
            parse_date((params.get("date_from") or "").strip()),
            parse_date((params.get("date_to") or "").strip()),
        )
    if period == "all":
        return period, parse_date((params.get("date_from") or "").strip()), parse_date((params.get("date_to") or "").strip())
    return DEFAULT_PERIOD, today.replace(day=1), today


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


def _filter_datetime(qs, field, date_from, date_to):
    if date_from:
        qs = qs.filter(**{f"{field}__gte": _day_bounds(date_from)[0]})
    if date_to:
        qs = qs.filter(**{f"{field}__lt": _day_bounds(date_to)[1]})
    return qs


def _filter_date(qs, field, date_from, date_to):
    if date_from:
        qs = qs.filter(**{f"{field}__gte": date_from})
    if date_to:
        qs = qs.filter(**{f"{field}__lte": date_to})
    return qs


def _doctor_id(params):
    params = _as_params(params)
    return (params.get("doctor_id") or params.get("doctor") or "").strip() or None


def _clinic_id(params):
    params = _as_params(params)
    return (params.get("clinic_id") or params.get("clinic") or "").strip() or None


def _specialty(params):
    params = _as_params(params)
    return (params.get("specialty") or "").strip() or None


def _period_payload(params):
    params = _as_params(params)
    period, date_from, date_to = period_dates(params)
    return {
        "period": period,
        "date_from": date_from.isoformat() if date_from else None,
        "date_to": date_to.isoformat() if date_to else None,
        "timezone": str(_tz()),
        "label": _period_label(period, date_from, date_to),
    }


def _period_label(period, date_from, date_to):
    names = {
        "today": "Today",
        "yesterday": "Yesterday",
        "last_7_days": "Last 7 days",
        "last_30_days": "Last 30 days",
        "this_month": "This month",
        "previous_month": "Previous month",
        "custom": "Custom",
        "all": "All dates",
    }
    name = names.get(period, period)
    if date_from and date_to:
        if date_from == date_to:
            return f"{name}: {date_from.isoformat()}"
        return f"{name}: {date_from.isoformat()} to {date_to.isoformat()}"
    return name


def _apply_encounter_filters(qs, params, doctor_field="doctor_id", clinic_field="clinic_id", specialty_field="doctor__primary_specialization"):
    doctor_id = _doctor_id(params)
    clinic_id = _clinic_id(params)
    specialty = _specialty(params)
    if doctor_id:
        qs = qs.filter(**{doctor_field: doctor_id})
    if clinic_id:
        qs = qs.filter(**{clinic_field: clinic_id})
    if specialty:
        qs = qs.filter(**{f"{specialty_field}__iexact": specialty})
    return qs


def completed_encounters(params):
    _, date_from, date_to = period_dates(params)
    qs = ClinicalEncounter.objects.filter(status__in=ENCOUNTER_TERMINAL_COMPLETED_STATUSES).annotate(
        completed_ts=Coalesce("closed_at", "consultation_end_time", "completed_at", "updated_at")
    )
    qs = _filter_datetime(qs, "completed_ts", date_from, date_to)
    return _apply_encounter_filters(qs, params)


def cancelled_no_show_encounters(params):
    _, date_from, date_to = period_dates(params)
    qs = ClinicalEncounter.objects.filter(status__in=CANCELLED_NO_SHOW_ENCOUNTER).annotate(
        event_ts=Coalesce(
            "cancelled_at",
            "closed_at",
            "consultation_end_time",
            "completed_at",
            "updated_at",
        )
    )
    qs = _filter_datetime(qs, "event_ts", date_from, date_to)
    return _apply_encounter_filters(qs, params)


def cancelled_no_show_appointments_without_encounter(params):
    _, date_from, date_to = period_dates(params)
    linked = ClinicalEncounter.objects.filter(appointment_id=OuterRef("pk"))
    qs = Appointment.objects.filter(status__in=CANCELLED_NO_SHOW_APPOINTMENT).annotate(has_encounter=Exists(linked)).filter(
        has_encounter=False
    )
    qs = _filter_date(qs, "appointment_date", date_from, date_to)
    return _apply_encounter_filters(qs, params)


def investigations(params):
    _, date_from, date_to = period_dates(params)
    qs = InvestigationItem.objects.filter(is_deleted=False)
    qs = _filter_datetime(qs, "created_at", date_from, date_to)
    return _apply_encounter_filters(
        qs,
        params,
        doctor_field="investigations__consultation__encounter__doctor_id",
        clinic_field="investigations__consultation__encounter__clinic_id",
        specialty_field="investigations__consultation__encounter__doctor__primary_specialization",
    )


def conversion_denominator(params):
    return investigations(params).exclude(status=InvestigationStatus.CANCELLED).filter(source__in=ELIGIBLE_CONVERSION_SOURCES)


def conversion_numerator(params):
    return conversion_denominator(params).filter(
        diagnostic_order_item__isnull=False,
        diagnostic_order_item__deleted_at__isnull=True,
    ).exclude(diagnostic_order_item__order__status=OrderStatus.CANCELLED)


def emr_orders(params):
    _, date_from, date_to = period_dates(params)
    qs = DiagnosticOrder.objects.filter(source="emr")
    qs = _filter_datetime(qs, "created_at", date_from, date_to)
    return _apply_encounter_filters(
        qs,
        params,
        doctor_field="doctor_id",
        clinic_field="encounter__clinic_id",
        specialty_field="doctor__primary_specialization",
    )


def emr_test_lines(params):
    order_ids = emr_orders(params).values("id")
    return DiagnosticOrderTestLine.objects.filter(order_id__in=order_ids)


def completed_test_lines(params):
    return emr_test_lines(params).filter(
        status=OrderTestLineStatus.COMPLETED,
        order_item__deleted_at__isnull=True,
    ).exclude(order__status=OrderStatus.CANCELLED)


def billable_orders(params):
    return emr_orders(params).exclude(status=OrderStatus.CANCELLED)


def billable_order_items(params):
    return DiagnosticOrderItem.objects.filter(
        order_id__in=billable_orders(params).values("id"),
        deleted_at__isnull=True,
    )


def completed_order_items(params):
    return (
        billable_order_items(params)
        .annotate(
            line_count=Count("test_lines"),
            completed_line_count=Count("test_lines", filter=Q(test_lines__status=OrderTestLineStatus.COMPLETED)),
        )
        .filter(line_count__gt=0, line_count=F("completed_line_count"))
    )


def _money(value):
    amount = Decimal(value or 0).quantize(Decimal("0.01"))
    return f"{amount:.2f}"


def _rupee_totals(items):
    totals = items.aggregate(
        selling=Sum("price_snapshot"),
        doctor=Sum("doctor_earning_snapshot"),
        lab=Sum("lab_payout_snapshot"),
        platform=Sum("platform_earning_snapshot"),
    )
    return {
        "selling_value": _money(totals["selling"]),
        "doctor_earning": _money(totals["doctor"]),
        "lab_payout": _money(totals["lab"]),
        "platform_earning": _money(totals["platform"]),
    }


def rupee_payload(params):
    ordered = _rupee_totals(billable_order_items(params))
    completed = _rupee_totals(completed_order_items(params))
    return {
        "ordered_selling_value": ordered["selling_value"],
        "completed_selling_value": completed["selling_value"],
        "doctor_earning": ordered["doctor_earning"],
        "lab_payout": ordered["lab_payout"],
        "platform_earning": ordered["platform_earning"],
        "completed_doctor_earning": completed["doctor_earning"],
        "completed_lab_payout": completed["lab_payout"],
        "completed_platform_earning": completed["platform_earning"],
    }


def finalized_prescriptions(params):
    _, date_from, date_to = period_dates(params)
    qs = Prescription.objects.filter(is_active=True, status=PrescriptionStatus.FINALIZED).annotate(
        activity_ts=Coalesce("finalized_at", "created_at")
    )
    qs = _filter_datetime(qs, "activity_ts", date_from, date_to)
    return _apply_encounter_filters(
        qs,
        params,
        doctor_field="consultation__encounter__doctor_id",
        clinic_field="consultation__encounter__clinic_id",
        specialty_field="consultation__encounter__doctor__primary_specialization",
    )


def medicine_lines(params):
    prescription_ids = finalized_prescriptions(params).values("id")
    return PrescriptionLine.objects.filter(prescription_id__in=prescription_ids, deleted_at__isnull=True)


def _conversion_rate(numerator, denominator):
    if denominator == 0:
        return None
    return round((numerator / denominator) * 100, 1)


def _visit_type_counts(encounters):
    walk_in = encounters.filter(
        Q(encounter_type="walk_in") | Q(appointment__booking_source="walk_in")
    ).distinct().count()
    follow_up = encounters.filter(
        Q(encounter_type="follow_up") | Q(appointment__appointment_type="follow_up")
    ).distinct().count()
    scheduled = encounters.filter(
        Q(encounter_type="appointment") | Q(appointment__booking_source="online", appointment__appointment_type="new")
    ).distinct().count()
    return {"walk_in": walk_in, "follow_up": follow_up, "scheduled": scheduled}


def _local_dates_from_datetimes(values):
    dates = set()
    for value in values:
        if value is None:
            continue
        local = timezone.localtime(value, _tz()) if timezone.is_aware(value) else timezone.make_aware(value, _tz())
        dates.add(local.date())
    return dates


def _activity_timestamps_for_doctor(doctor_id, params):
    scoped = _as_params(params)
    scoped["doctor_id"] = str(doctor_id)
    stamps = []
    stamps.extend(completed_encounters(scoped).values_list("completed_ts", flat=True))
    stamps.extend(finalized_prescriptions(scoped).values_list("activity_ts", flat=True))
    stamps.extend(investigations(scoped).values_list("created_at", flat=True))
    stamps.extend(emr_orders(scoped).values_list("created_at", flat=True))
    return [stamp for stamp in stamps if stamp is not None]


def _adoption_for_doctor(doctor_id, params):
    stamps = _activity_timestamps_for_doctor(doctor_id, params)
    dates = _local_dates_from_datetimes(stamps)
    last = max(stamps) if stamps else None
    return {
        "active_days": len(dates),
        "last_activity": _recorded_datetime(last),
        "login_frequency": NOT_RECORDED,
    }


def _doctor_name(row):
    first = (row.user.first_name or "").strip()
    last = (row.user.last_name or "").strip()
    name = f"{first} {last}".strip()
    return name or str(row.id)


def _doctor_row(row, params):
    scoped = _as_params(params)
    scoped["doctor_id"] = str(row.id)
    completed = completed_encounters(scoped).count()
    tests = investigations(scoped).count()
    orders = emr_orders(scoped).count()
    medicines = medicine_lines(scoped).count()
    denominator = conversion_denominator(scoped).count()
    numerator = conversion_numerator(scoped).count()
    adoption = _adoption_for_doctor(row.id, params)
    rupees = rupee_payload(scoped)
    return {
        "id": str(row.id),
        "name": _doctor_name(row),
        "specialty": row.primary_specialization or NOT_RECORDED,
        "consultations": completed,
        "tests_advised": tests,
        "tests_completed": completed_test_lines(scoped).count(),
        "orders_generated": orders,
        "medicines": medicines,
        "conversion_numerator": numerator,
        "conversion_denominator": denominator,
        "conversion": _conversion_rate(numerator, denominator),
        "ordered_selling_value": rupees["ordered_selling_value"],
        "completed_selling_value": rupees["completed_selling_value"],
        "doctor_earning": rupees["doctor_earning"],
        "lab_payout": rupees["lab_payout"],
        "platform_earning": rupees["platform_earning"],
        "active_days": adoption["active_days"],
        "last_activity": adoption["last_activity"],
        "login_frequency": NOT_RECORDED,
        "href": f"/super-admin-dashboard/doctor-performance/{row.id}/",
    }


def _matching_doctors(params):
    qs = Doctor.objects.select_related("user").all()
    doctor_id = _doctor_id(params)
    specialty = _specialty(params)
    clinic_id = _clinic_id(params)
    if doctor_id:
        qs = qs.filter(id=doctor_id)
    if specialty:
        qs = qs.filter(primary_specialization__iexact=specialty)
    if clinic_id:
        qs = qs.filter(clinics__id=clinic_id).distinct()
    return qs.order_by("user__first_name", "user__last_name", "id")


def _has_period_activity(row):
    return any(
        [
            row["consultations"],
            row["tests_advised"],
            row["tests_completed"],
            row["orders_generated"],
            row["medicines"],
            row["active_days"],
        ]
    )


def overview_payload(params):
    completed = completed_encounters(params)
    cancelled_encounters = cancelled_no_show_encounters(params)
    cancelled_appointments = cancelled_no_show_appointments_without_encounter(params)
    tests = investigations(params)
    denominator = conversion_denominator(params)
    numerator = conversion_numerator(params)
    orders = emr_orders(params)
    lines = emr_test_lines(params)
    completed_lines = completed_test_lines(params)
    prescriptions = finalized_prescriptions(params)
    medicines = medicine_lines(params)
    rupees = rupee_payload(params)
    doctors_with_activity = completed.exclude(doctor_id__isnull=True).values("doctor_id").distinct().count()
    unattributed = completed.filter(doctor_id__isnull=True).count()
    denominator_count = denominator.count()
    numerator_count = numerator.count()
    return {
        "period": _period_payload(params),
        "kpis": {
            "completed_consultations": completed.count(),
            "tests_prescribed": tests.count(),
            "orders_generated": orders.count(),
            "medicines_prescribed": medicines.count(),
            "tests_completed": completed_lines.count(),
            "ordered_selling_value": rupees["ordered_selling_value"],
            "completed_selling_value": rupees["completed_selling_value"],
            "doctor_earning": rupees["doctor_earning"],
            "lab_payout": rupees["lab_payout"],
            "platform_earning": rupees["platform_earning"],
        },
        "consultations": {
            "completed": completed.count(),
            "cancelled": cancelled_encounters.filter(status="cancelled").count()
            + cancelled_appointments.filter(status="cancelled").count(),
            "no_show": cancelled_encounters.filter(status="no_show").count()
            + cancelled_appointments.filter(status="no_show").count(),
            "unattributed": unattributed,
            "visit_types": _visit_type_counts(completed),
        },
        "diagnostics": {
            "tests_prescribed": tests.count(),
            "catalog_advised": tests.filter(source=InvestigationSource.CATALOG).count(),
            "packages_advised": tests.filter(source=InvestigationSource.PACKAGE).count(),
            "custom_advised": tests.filter(source=InvestigationSource.CUSTOM).count(),
            "orders_generated": orders.count(),
            "test_lines": lines.count(),
            "tests_completed": completed_lines.count(),
            "conversion_numerator": numerator_count,
            "conversion_denominator": denominator_count,
            "conversion": _conversion_rate(numerator_count, denominator_count),
            "unlinked_eligible": denominator_count - numerator_count,
            **rupees,
        },
        "medicines": {
            "prescriptions": prescriptions.count(),
            "medicine_items": medicines.count(),
            "consultations_with_medicines": prescriptions.values("consultation_id").distinct().count(),
        },
        "adoption": {
            "doctors_with_activity": doctors_with_activity,
            "login_frequency": NOT_RECORDED,
        },
        "count_sources": COUNT_SOURCES,
        "date_fields": DATE_FIELDS,
        "metric_definitions": METRIC_DEFINITIONS,
        "unavailable": UNAVAILABLE,
        "filters": {
            "doctor_id": _doctor_id(params),
            "clinic_id": _clinic_id(params),
            "specialty": _specialty(params),
        },
    }


def trends_payload(params):
    period, date_from, date_to = period_dates(params)
    if not date_from or not date_to:
        today = timezone.localdate()
        date_from = date_from or today.replace(day=1)
        date_to = date_to or today
    days = []
    cursor = date_from
    while cursor <= date_to:
        day_params = _as_params(params)
        day_params["period"] = "custom"
        day_params["date_from"] = cursor.isoformat()
        day_params["date_to"] = cursor.isoformat()
        days.append(
            {
                "date": cursor.isoformat(),
                "completed_consultations": completed_encounters(day_params).count(),
                "tests_prescribed": investigations(day_params).count(),
                "orders_generated": emr_orders(day_params).count(),
                "medicines_prescribed": medicine_lines(day_params).count(),
                "tests_completed": completed_test_lines(day_params).count(),
                "ordered_selling_value": rupee_payload(day_params)["ordered_selling_value"],
            }
        )
        cursor += timedelta(days=1)
    return {
        "period": _period_payload(params) | {"period": period, "date_from": date_from.isoformat(), "date_to": date_to.isoformat()},
        "results": days,
        "metric_definitions": METRIC_DEFINITIONS,
    }


def doctors_payload(params, page, page_size):
    rows = []
    doctor_id = _doctor_id(params)
    for row in _matching_doctors(params):
        payload = _doctor_row(row, params)
        if doctor_id or _has_period_activity(payload):
            rows.append(payload)
    paged = paginate(rows, page, page_size)
    paged["period"] = _period_payload(params)
    paged["metric_definitions"] = METRIC_DEFINITIONS
    return paged


def get_doctor(doctor_id):
    return Doctor.objects.select_related("user").filter(id=doctor_id).first()


def doctor_detail_payload(doctor_row, params):
    scoped = _as_params(params)
    scoped["doctor_id"] = str(doctor_row.id)
    overview = overview_payload(scoped)
    adoption = _adoption_for_doctor(doctor_row.id, params)
    overview["doctor"] = {
        "id": str(doctor_row.id),
        "name": _doctor_name(doctor_row),
        "specialty": doctor_row.primary_specialization or NOT_RECORDED,
        "application_status": doctor_row.application_status,
    }
    overview["adoption"] = {
        **overview["adoption"],
        "active_days": adoption["active_days"],
        "last_activity": adoption["last_activity"],
        "login_frequency": NOT_RECORDED,
    }
    overview["trends"] = trends_payload(scoped)["results"]
    return overview


def filters_payload():
    doctors = [
        {
            "id": str(row.id),
            "name": _doctor_name(row),
            "specialty": row.primary_specialization or NOT_RECORDED,
        }
        for row in Doctor.objects.select_related("user").order_by("user__first_name", "user__last_name")
    ]
    clinics = []
    seen = set()
    for row in ClinicalEncounter.objects.exclude(clinic_id__isnull=True).values("clinic_id", "clinic__name").distinct():
        clinic_id = str(row["clinic_id"])
        if clinic_id in seen:
            continue
        seen.add(clinic_id)
        clinics.append({"id": clinic_id, "name": row["clinic__name"] or clinic_id})
    specialties = sorted(
        {
            value
            for value in Doctor.objects.exclude(primary_specialization__isnull=True)
            .exclude(primary_specialization="")
            .values_list("primary_specialization", flat=True)
        }
    )
    return {
        "doctors": doctors,
        "clinics": clinics,
        "specialties": specialties,
        "periods": [
            "today",
            "yesterday",
            "last_7_days",
            "last_30_days",
            "this_month",
            "previous_month",
            "custom",
        ],
        "default_period": DEFAULT_PERIOD,
    }
