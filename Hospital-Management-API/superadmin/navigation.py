"""Locked Super Admin sidebar. Each item declares the portal view permission it needs."""

from __future__ import annotations

from account.models import User
from superadmin.permissions.catalog import user_has_portal_permission

LANDING_PATH = "/super-admin-dashboard/"

NAVIGATION_GROUPS: tuple[dict, ...] = (
    {
        "id": "overview",
        "title": None,
        "items": (
            {
                "id": "overview",
                "title": "Overview Dashboard",
                "href": "/super-admin-dashboard/",
                "permission": "overview.view",
                "module": "overview",
            },
        ),
    },
    {
        "id": "healthcare",
        "title": "User and Healthcare Management",
        "items": (
            {
                "id": "doctors",
                "title": "Doctor",
                "href": "/super-admin-dashboard/doctors/",
                "permission": "doctor.view",
                "module": "doctors",
            },
            {
                "id": "clinics",
                "title": "Clinic",
                "href": "/super-admin-dashboard/clinics/",
                "permission": "clinic.view",
                "module": "clinics",
            },
            {
                "id": "labs",
                "title": "Lab",
                "href": "/super-admin-dashboard/labs/",
                "permission": "lab.view",
                "module": "labs",
            },
            {
                "id": "patients",
                "title": "Patient",
                "href": "/super-admin-dashboard/patients/",
                "permission": "patient.view",
                "module": "patients",
            },
        ),
    },
    {
        "id": "diagnostics",
        "title": "Diagnostic Operations",
        "items": (
            {
                "id": "orders",
                "title": "Orders",
                "href": "/super-admin-dashboard/orders/",
                "permission": "diagnostic_order.view",
                "module": "orders",
            },
            {
                "id": "assignments",
                "title": "Lab Assignments and Routing",
                "href": "/super-admin-dashboard/assignments/",
                "permission": "routing.view",
                "module": "assignments",
            },
            {
                "id": "collections",
                "title": "Sample Collection",
                "href": "/super-admin-dashboard/collections/",
                "permission": "collection.view",
                "module": "collections",
            },
            {
                "id": "reports",
                "title": "Test Execution and Reports",
                "href": "/super-admin-dashboard/reports/",
                "permission": "report.view",
                "module": "reports",
            },
            {
                "id": "report_delivery",
                "title": "Report Delivery",
                "href": "/super-admin-dashboard/report-delivery/",
                "permission": "report_delivery.view",
                "module": "report-delivery",
            },
        ),
    },
    {
        "id": "performance",
        "title": "Performance and Business",
        "items": (
            {
                "id": "doctor_performance",
                "title": "Doctor Performance",
                "href": "/super-admin-dashboard/doctor-performance/",
                "permission": "doctor_performance.view",
                "module": "doctor-performance",
            },
            {
                "id": "lab_performance",
                "title": "Lab Performance",
                "href": "/super-admin-dashboard/lab-performance/",
                "permission": "lab_performance.view",
                "module": "lab-performance",
            },
            {
                "id": "revenue",
                "title": "Revenue and Settlements",
                "href": "/super-admin-dashboard/revenue/",
                "permission": "finance.view",
                "module": "revenue",
            },
        ),
    },
    {
        "id": "support",
        "title": "Support",
        "items": (
            {
                "id": "support_tickets",
                "title": "Support Tickets",
                "href": "/super-admin-dashboard/support/",
                "permission": "support.view",
                "module": "support",
            },
            {
                "id": "feedback",
                "title": "Feedback",
                "href": "/super-admin-dashboard/feedback/",
                "permission": "feedback.view",
                "module": "feedback",
            },
        ),
    },
    {
        "id": "platform",
        "title": "Platform Administration",
        "items": (
            {
                "id": "medicines",
                "title": "Medicine Catalogue",
                "href": "/super-admin-dashboard/medicines/",
                "permission": "medicine.view",
                "module": "medicines",
            },
            {
                "id": "diagnostic_catalog",
                "title": "Diagnostic Test Catalogue",
                "href": "/super-admin-dashboard/diagnostic-catalog/",
                "permission": "diagnostic_catalog.view",
                "module": "diagnostic-catalog",
            },
            {
                "id": "admin_users",
                "title": "Admin Users and Permissions",
                "href": "/super-admin-dashboard/admin-users/",
                "permission": "admin_user.view",
                "module": "admin-users",
            },
            {
                "id": "audit",
                "title": "Audit Logs",
                "href": "/super-admin-dashboard/audit/",
                "permission": "audit.view",
                "module": "audit",
            },
        ),
    },
)


def iter_navigation_items():
    for group in NAVIGATION_GROUPS:
        for item in group["items"]:
            yield item


def navigation_item_for_module(module: str) -> dict | None:
    for item in iter_navigation_items():
        if item["module"] == module:
            return item
    return None


def navigation_for_user(user: User) -> list[dict]:
    groups: list[dict] = []
    for group in NAVIGATION_GROUPS:
        items = [
            dict(item)
            for item in group["items"]
            if user_has_portal_permission(user, item["permission"])
        ]
        if items:
            groups.append(
                {
                    "id": group["id"],
                    "title": group["title"],
                    "items": items,
                }
            )
    return groups
