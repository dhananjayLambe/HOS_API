"""Super Admin clinic management APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import clinic_admin


class SuperAdminClinicBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "clinic.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None

    def get_clinic(self, clinic_id):
        return clinic_admin.get_clinic(clinic_id)


class SuperAdminClinicListView(SuperAdminClinicBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        qs = clinic_admin.clinic_queryset(request.query_params)
        page = max(int(request.query_params.get("page") or 1), 1)
        page_size = min(max(int(request.query_params.get("page_size") or 20), 1), 100)
        total = qs.count()
        start = (page - 1) * page_size
        rows = [clinic_admin.serialize_list_row(row) for row in qs[start : start + page_size]]
        return Response(
            {
                "count": total,
                "page": page,
                "page_size": page_size,
                "results": rows,
                "counts": clinic_admin.live_counts(request.query_params),
            }
        )


class SuperAdminClinicDetailView(SuperAdminClinicBaseView):
    def get(self, request, clinic_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_clinic(clinic_id)
        if row is None:
            return Response({"error": "Clinic not found."}, status=404)
        return Response(clinic_admin.serialize_detail(row))


class SuperAdminClinicApproveView(SuperAdminClinicBaseView):
    def post(self, request, clinic_id):
        denied = self.deny_if_missing(request, "clinic.approve")
        if denied:
            return denied
        row = self.get_clinic(clinic_id)
        if row is None:
            return Response({"error": "Clinic not found."}, status=404)
        try:
            clinic_admin.approve_clinic(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "approved"})


class SuperAdminClinicRejectView(SuperAdminClinicBaseView):
    def post(self, request, clinic_id):
        denied = self.deny_if_missing(request, "clinic.approve")
        if denied:
            return denied
        row = self.get_clinic(clinic_id)
        if row is None:
            return Response({"error": "Clinic not found."}, status=404)
        try:
            clinic_admin.reject_clinic(row, request.user, (request.data.get("reason") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "rejected"})


class SuperAdminClinicActivateView(SuperAdminClinicBaseView):
    def post(self, request, clinic_id):
        denied = self.deny_if_missing(request, "clinic.suspend")
        if denied:
            return denied
        row = self.get_clinic(clinic_id)
        if row is None:
            return Response({"error": "Clinic not found."}, status=404)
        try:
            clinic_admin.activate_clinic(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "activated"})


class SuperAdminClinicDeactivateView(SuperAdminClinicBaseView):
    def post(self, request, clinic_id):
        denied = self.deny_if_missing(request, "clinic.suspend")
        if denied:
            return denied
        row = self.get_clinic(clinic_id)
        if row is None:
            return Response({"error": "Clinic not found."}, status=404)
        try:
            clinic_admin.deactivate_clinic(row, request.user, (request.data.get("reason") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "deactivated"})
