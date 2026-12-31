"""Placeholder Overview payload — GET /api/superadmin/overview/."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import HasPortalPermission, IsSuperAdminUser
from superadmin.overview import overview_payload


class SuperAdminOverviewView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser, HasPortalPermission]
    required_portal_permission = "overview.view"

    def get(self, request):
        return Response(overview_payload())
