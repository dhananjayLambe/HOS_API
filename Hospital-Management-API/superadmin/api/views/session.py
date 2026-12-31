"""Authenticated Super Admin session — GET /api/superadmin/me/."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.navigation import LANDING_PATH
from superadmin.permissions.catalog import portal_permissions_for_user


class SuperAdminSessionView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]

    def get(self, request):
        user = request.user
        return Response(
            {
                "user": {
                    "id": str(user.id),
                    "username": user.username or "",
                    "first_name": user.first_name or "",
                    "last_name": user.last_name or "",
                    "email": user.email or "",
                },
                "role": "superadmin",
                "permissions": portal_permissions_for_user(user),
                "landing_path": LANDING_PATH,
            }
        )
