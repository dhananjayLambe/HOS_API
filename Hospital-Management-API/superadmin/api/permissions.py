"""Permissions for Super Admin dashboard APIs."""

from rest_framework.permissions import BasePermission

from account.services.super_admin_service import user_is_super_admin_principal
from superadmin.permissions.catalog import user_has_portal_permission


class IsSuperAdminUser(BasePermission):
    """Authenticated staff Super Admin principal."""

    message = "Super Admin access is required."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_staff
            and user_is_super_admin_principal(user)
        )


class HasPortalPermission(BasePermission):
    """Require a portal permission declared on the view as ``required_portal_permission``."""

    message = "You do not have permission to access this Super Admin resource."

    def has_permission(self, request, view):
        portal_key = getattr(view, "required_portal_permission", None)
        if not portal_key:
            return True
        return user_has_portal_permission(request.user, portal_key)
