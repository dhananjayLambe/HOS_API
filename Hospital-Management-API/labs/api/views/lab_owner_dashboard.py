"""Monthly Revenue summary and drill-down."""

from __future__ import annotations

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from labs.api.permissions import IsLabAdminUser
from labs.api.services.lab_owner_metrics import OwnerMetricsError, build_owner_business, build_owner_summary
from labs.api.services.lab_session_resolver import LabSessionDenied, require_lab_operational_access


class LabOwnerDashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated, IsLabAdminUser]

    def get(self, request):
        resolved = require_lab_operational_access(request)
        if isinstance(resolved, LabSessionDenied):
            return resolved.response
        try:
            data = build_owner_summary(
                resolved.lab_user,
                month=request.query_params.get("month"),
                branch_id=request.query_params.get("branch_id"),
            )
        except OwnerMetricsError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response(data)


class LabOwnerDashboardBusinessView(APIView):
    permission_classes = [IsAuthenticated, IsLabAdminUser]

    def get(self, request):
        resolved = require_lab_operational_access(request)
        if isinstance(resolved, LabSessionDenied):
            return resolved.response
        try:
            data = build_owner_business(
                resolved.lab_user,
                month=request.query_params.get("month"),
                branch_id=request.query_params.get("branch_id"),
                group=request.query_params.get("group"),
            )
        except OwnerMetricsError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return Response(data)
