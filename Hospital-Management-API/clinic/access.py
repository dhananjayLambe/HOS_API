"""Clinic administrator platform-access checks."""

from __future__ import annotations

from clinic.models import ClinicAdminProfile


def clinic_admin_access_error(user) -> str | None:
    """Return a login/access error when the clinic admin cannot use the platform."""
    if not user or not getattr(user, "is_authenticated", False):
        return "Authentication required."
    if not user.is_active:
        return "Clinic access is inactive. Contact support."
    try:
        profile = user.clinic_admin_profile
    except ClinicAdminProfile.DoesNotExist:
        return "ClinicAdmin profile not found."
    clinic = profile.clinic
    if clinic.status != "approved" or not clinic.is_approved:
        return "Clinic approval is pending. Contact support."
    if clinic.access_status != "active":
        return "Clinic access is inactive. Contact support."
    return None


def clinic_admin_has_platform_access(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if not user.groups.filter(name="clinic_admin").exists():
        return False
    return clinic_admin_access_error(user) is None
