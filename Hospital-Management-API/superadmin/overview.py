"""Overview contract. Doctor metrics use locked onboarding statuses. Patient totals count unique accounts. Diagnostic orders count DiagnosticOrder rows."""

from __future__ import annotations

NOT_CONNECTED = "not_connected"
CONNECTED = "connected"


def _metric(key: str, label: str) -> dict:
    return {
        "key": key,
        "label": label,
        "value": None,
        "status": NOT_CONNECTED,
    }


def _connected(key: str, label: str, value: int) -> dict:
    return {
        "key": key,
        "label": label,
        "value": value,
        "status": CONNECTED,
    }


def overview_payload() -> dict:
    from clinic.models import Clinic
    from doctor.models import doctor
    from labs.choices.auth import RegistrationStatus
    from labs.models import LabDocument, LabOrganization
    from diagnostics_engine.models.orders import DiagnosticOrder
    from labs.choices.workflow import LabAssignmentStatus
    from labs.models.lab_workflow import LabOrderAssignment
    from patient_account.models import PatientAccount
    from superadmin.services.collection_admin import open_collections_queue_count
    from superadmin.services.report_admin import open_reports_queue_count

    total_doctors = doctor.objects.count()
    pending_approvals = doctor.objects.filter(
        application_status__in=["submitted", "resubmitted", "correction_requested"]
    ).count()
    pending_kyc = doctor.objects.filter(kyc_overall_status__in=["pending_review", "incomplete", "failed"]).count()
    pending_clinics = Clinic.objects.filter(status="pending").count()
    total_labs = LabOrganization.objects.filter(is_deleted=False).count()
    pending_labs = LabOrganization.objects.filter(
        is_deleted=False,
        registration_status__in=[RegistrationStatus.PENDING, RegistrationStatus.UNDER_REVIEW],
    ).count()
    pending_lab_documents = LabDocument.objects.filter(is_deleted=False, is_verified=False).count()
    total_patients = PatientAccount.objects.count()
    diagnostic_orders = DiagnosticOrder.objects.count()
    orders_awaiting_lab = LabOrderAssignment.objects.filter(status=LabAssignmentStatus.PENDING).count()
    collections = open_collections_queue_count()
    reports = open_reports_queue_count()
    return {
        "metrics": [
            _connected("total_doctors", "Total Doctors", total_doctors),
            _connected("total_labs", "Total Labs", total_labs),
            _connected("total_patients", "Total Patients", total_patients),
            _connected("diagnostic_orders", "Diagnostic Orders", diagnostic_orders),
        ],
        "queues": [
            {**_connected("doctor_approvals", "Doctor approvals", pending_approvals), "href": "/super-admin-dashboard/doctors/"},
            {**_connected("doctor_kyc", "Doctor KYC", pending_kyc), "href": "/super-admin-dashboard/doctors/"},
            {**_connected("clinic_approvals", "Clinic approvals", pending_clinics), "href": "/super-admin-dashboard/clinics/"},
            {**_connected("lab_approvals", "Lab approvals", pending_labs), "href": "/super-admin-dashboard/labs/"},
            {**_connected("lab_documents", "Lab documents", pending_lab_documents), "href": "/super-admin-dashboard/labs/"},
            {**_connected("orders_awaiting_lab", "Orders awaiting lab acceptance", orders_awaiting_lab), "href": "/super-admin-dashboard/orders/"},
            {**_connected("collections", "Collections", collections), "href": "/super-admin-dashboard/collections/"},
            {**_connected("reports", "Reports", reports), "href": "/super-admin-dashboard/reports/"},
            {**_metric("support", "Support"), "href": "/super-admin-dashboard/support/"},
        ],
        "lifecycle": [
            {"step": 1, "key": "order_created", "label": "Doctor creates diagnostic order"},
            {"step": 2, "key": "routed", "label": "System routes tests to eligible labs"},
            {"step": 3, "key": "lab_accepted", "label": "Lab accepts assignment"},
            {"step": 4, "key": "collection_arranged", "label": "Patient collection or lab visit is arranged"},
            {"step": 5, "key": "samples_collected", "label": "Samples are collected"},
            {"step": 6, "key": "tests_processed", "label": "Tests are processed"},
            {"step": 7, "key": "reports_uploaded", "label": "Lab uploads test reports"},
            {"step": 8, "key": "reports_delivered", "label": "Reports are delivered to the patient and doctor"},
        ],
        "performance": [
            {**_metric("doctor_orders", "Doctor-wise diagnostic orders"), "href": "/super-admin-dashboard/doctor-performance/"},
            {**_metric("doctor_delivered_reports", "Doctor-wise delivered reports"), "href": "/super-admin-dashboard/doctor-performance/"},
            {**_metric("lab_orders", "Lab-wise orders and completion"), "href": "/super-admin-dashboard/lab-performance/"},
            {**_metric("lab_turnaround", "Lab-wise turnaround time"), "href": "/super-admin-dashboard/lab-performance/"},
        ],
        "revenue": [
            _metric("monthly_selling_value", "Monthly selling value"),
            _metric("lab_payout", "Lab payout"),
            _metric("platform_fee", "Platform fee"),
            _metric("doctor_earning", "Doctor earning"),
        ],
    }
