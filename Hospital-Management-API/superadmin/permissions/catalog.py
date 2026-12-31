"""Portal permission catalog for the Super Admin dashboard.

Keys use ``resource.action``. View, create, and update map to Django model
permissions. Custom actions are reserved until the owning module adds them.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.contrib.auth.models import Permission

from account.models import User
from account.services.super_admin_service import user_is_super_admin_principal


@dataclass(frozen=True)
class PortalPermission:
    key: str
    django_permission: str | None
    reserved: bool = False


def _crud(resource: str, django_app: str, django_model: str) -> tuple[PortalPermission, ...]:
    model = django_model.lower()
    return (
        PortalPermission(f"{resource}.view", f"{django_app}.view_{model}"),
        PortalPermission(f"{resource}.create", f"{django_app}.add_{model}"),
        PortalPermission(f"{resource}.update", f"{django_app}.change_{model}"),
    )


def _reserved(resource: str, *actions: str) -> tuple[PortalPermission, ...]:
    return tuple(
        PortalPermission(f"{resource}.{action}", None, reserved=True) for action in actions
    )


PORTAL_PERMISSIONS: tuple[PortalPermission, ...] = (
    PortalPermission("overview.view", None),
    *_crud("doctor", "doctor", "doctor"),
    *_reserved("doctor", "approve", "verify_kyc", "suspend"),
    *_crud("clinic", "clinic", "clinic"),
    *_reserved("clinic", "approve", "verify_kyc", "suspend"),
    *_crud("lab", "labs", "laborganization"),
    *_reserved("lab", "approve", "verify_kyc", "suspend"),
    *_crud("patient", "patient_account", "patientaccount"),
    *_reserved("patient", "suspend"),
    *_crud("diagnostic_order", "diagnostics_engine", "diagnosticorder"),
    *_crud("routing", "diagnostics_engine", "routinglaborderassignment"),
    *_crud("collection", "labs", "labcollectionrequest"),
    *_crud("report", "diagnostics_engine", "diagnosticreport"),
    *_crud("report_delivery", "labs", "labreportdeliverylog"),
    *_crud("doctor_performance", "doctor", "doctor"),
    *_crud("lab_performance", "labs", "laborganization"),
    PortalPermission("finance.view", None),
    PortalPermission("finance.create", None),
    PortalPermission("finance.update", None),
    *_reserved("finance", "approve"),
    *_crud("support", "support", "supportticket"),
    *_reserved("support", "assign"),
    *_crud("feedback", "doctor", "doctorfeedback"),
    *_crud("medicine", "medicines", "medicineproduct"),
    *_crud("diagnostic_catalog", "diagnostics_engine", "diagnosticservicemaster"),
    *_crud("admin_user", "account", "user"),
    *_crud("audit", "business_audit", "businessaudit"),
)

_PERMISSION_BY_KEY = {item.key: item for item in PORTAL_PERMISSIONS}


def django_permission_for(portal_key: str) -> str | None:
    item = _PERMISSION_BY_KEY.get(portal_key)
    if item is None:
        return None
    return item.django_permission


def _django_permission_exists(django_permission: str) -> bool:
    app_label, _, codename = django_permission.partition(".")
    if not app_label or not codename:
        return False
    return Permission.objects.filter(
        content_type__app_label=app_label,
        codename=codename,
    ).exists()


def user_has_portal_permission(user: User, portal_key: str) -> bool:
    if not user or not user.is_authenticated or not user.is_active or not user.is_staff:
        return False
    if not user_is_super_admin_principal(user):
        return False

    item = _PERMISSION_BY_KEY.get(portal_key)
    if item is None:
        return False

    if item.django_permission:
        if user.has_perm(item.django_permission):
            return True
        if _django_permission_exists(item.django_permission):
            return False
        return True

    return True


def portal_permissions_for_user(user: User) -> list[str]:
    return [item.key for item in PORTAL_PERMISSIONS if user_has_portal_permission(user, item.key)]
