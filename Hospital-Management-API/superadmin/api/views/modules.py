"""Placeholder module access check — GET /api/superadmin/modules/<module>/."""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.navigation import navigation_item_for_module
from superadmin.permissions.catalog import user_has_portal_permission


class SuperAdminModuleView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]

    def get(self, request, module: str):
        item = navigation_item_for_module(module)
        if item is None or module == "overview":
            return Response({"error": "Unknown Super Admin module."}, status=status.HTTP_404_NOT_FOUND)
        if not user_has_portal_permission(request.user, item["permission"]):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        module_status = "implemented" if module in {"doctors", "clinics", "labs", "patients", "orders", "assignments", "collections", "reports", "doctor-performance", "lab-performance"} else "not_implemented"
        return Response(
            {
                "module": module,
                "title": item["title"],
                "permission": item["permission"],
                "status": module_status,
            }
        )
