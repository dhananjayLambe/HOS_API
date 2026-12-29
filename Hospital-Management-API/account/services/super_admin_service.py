"""Create or refresh a product Super Admin account on the shared staff User model."""

from __future__ import annotations

import re

from django.contrib.auth.models import Group, Permission
from django.db import transaction

from account.models import User

PHONE_REGEX = re.compile(r"^\d{10,15}$")
SUPER_ADMIN_GROUPS = ("superadmin", "admin")
BLOCKED_STAFF_GROUPS = (
    "doctor",
    "labadmin",
    "helpdesk",
    "helpdesk_admin",
    "patient",
    "clinic_admin",
)


class SuperAdminAccountError(ValueError):
    """Raised when a Super Admin account cannot be created or updated."""


def phone_is_valid(phone: str) -> bool:
    return bool(phone and PHONE_REGEX.match(phone))


def user_group_names(user: User) -> set[str]:
    return set(user.groups.values_list("name", flat=True))


def user_has_blocked_staff_group(user: User) -> bool:
    return bool(user_group_names(user) & set(BLOCKED_STAFF_GROUPS))


def user_is_super_admin_principal(user: User) -> bool:
    names = user_group_names(user)
    return bool(names & set(SUPER_ADMIN_GROUPS)) and not bool(names & set(BLOCKED_STAFF_GROUPS))


@transaction.atomic
def ensure_super_admin(
    *,
    phone: str,
    first_name: str,
    last_name: str,
    email: str | None = None,
) -> tuple[User, bool]:
    """Create or update the Super Admin user for this mobile number.

    Returns ``(user, created)``. Refuses phones already used by doctor, lab,
    helpdesk, patient, or clinic-admin accounts.
    """
    phone = (phone or "").strip()
    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    email = (email or "").strip()

    if not phone_is_valid(phone):
        raise SuperAdminAccountError("phone must be 10 to 15 digits.")
    if not first_name or not last_name:
        raise SuperAdminAccountError("first_name and last_name are required.")

    existing = User.objects.filter(username=phone).first()
    if existing and user_has_blocked_staff_group(existing):
        blocked = sorted(user_group_names(existing) & set(BLOCKED_STAFF_GROUPS))
        raise SuperAdminAccountError(
            f"Phone {phone} already belongs to a {', '.join(blocked)} account."
        )

    created = existing is None
    if created:
        user = User(
            username=phone,
            first_name=first_name[:150],
            last_name=last_name[:150],
            email=email or f"{phone}@superadmin.local",
            is_active=True,
            is_staff=True,
            is_superuser=False,
            status=True,
        )
        user.set_unusable_password()
        user.save()
    else:
        user = existing
        user.first_name = first_name[:150]
        user.last_name = last_name[:150]
        if email:
            user.email = email
        user.is_active = True
        user.is_staff = True
        user.is_superuser = False
        user.status = True
        user.set_unusable_password()
        user.save()

    for group_name in SUPER_ADMIN_GROUPS:
        group, _ = Group.objects.get_or_create(name=group_name)
        user.groups.add(group)

    user.user_permissions.set(Permission.objects.all())
    return user, created
