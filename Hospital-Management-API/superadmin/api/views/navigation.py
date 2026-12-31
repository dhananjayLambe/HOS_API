"""Permission-filtered Super Admin navigation — GET /api/superadmin/navigation/."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.navigation import navigation_for_user


class SuperAdminNavigationView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]

    def get(self, request):
        return Response({"groups": navigation_for_user(request.user)})
