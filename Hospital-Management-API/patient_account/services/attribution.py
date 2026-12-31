"""Original patient-account acquisition writes."""

from __future__ import annotations

from account.models import User


def staff_onboarding_source(user: User) -> str:
    """Return the stored source for a doctor or clinic-staff create."""
    try:
        if getattr(user, "helpdesk_profile", None) is not None:
            return "clinic"
    except Exception:
        pass
    if user.groups.filter(name__in=["helpdesk", "helpdesk_admin"]).exists():
        return "clinic"
    return "doctor"


def create_staff_patient_account(user: User, created_by: User):
    """Create a new account with immutable original creator and source."""
    from patient_account.models import PatientAccount

    return PatientAccount.objects.create(
        user=user,
        created_by=created_by,
        onboarding_source=staff_onboarding_source(created_by),
    )


def create_self_patient_account(user: User):
    """Create a self-registered account attributed to the patient user."""
    from patient_account.models import PatientAccount

    return PatientAccount.objects.create(
        user=user,
        created_by=user,
        onboarding_source="self",
    )
