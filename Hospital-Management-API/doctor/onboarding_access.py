"""Doctor login and API access rules for onboarding."""

from __future__ import annotations

from doctor.models import doctor


BLOCKED_ACCESS = {"blocked", "suspended", "deactivated"}


def doctor_account_is_login_eligible(user) -> tuple[bool, str]:
    if not user or not user.is_active:
        return False, "User exists but not yet approved by Admin."
    profile = getattr(user, "doctor", None)
    if profile is None:
        try:
            profile = doctor.objects.filter(user=user).first()
        except Exception:
            profile = None
    if profile is None:
        return True, ""
    if profile.account_access_status in BLOCKED_ACCESS:
        if profile.application_status == "rejected":
            reason = profile.rejection_reason or "Not specified"
            return False, f"Your registration was rejected. Reason: {reason}"
        if profile.account_access_status == "suspended":
            return False, "Your doctor account is suspended."
        if profile.account_access_status == "deactivated":
            return False, "Your doctor account is deactivated."
        return False, "User exists but not yet approved by Admin."
    if profile.application_status in {
        "draft",
        "submitted",
        "correction_requested",
        "resubmitted",
        "rejected",
    }:
        return False, "User exists but not yet approved by Admin."
    return True, ""


def doctor_has_clinical_access(user) -> bool:
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if not user.groups.filter(name="doctor").exists():
        return False
    eligible, _ = doctor_account_is_login_eligible(user)
    return eligible
