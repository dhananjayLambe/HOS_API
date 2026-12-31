"""Super Admin read-only doctor performance APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import doctor_performance_admin


def _page_params(params):
    try:
        page = max(int(params.get("page") or 1), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = min(max(int(params.get("page_size") or 20), 1), 100)
    except (TypeError, ValueError):
        page_size = 20
    return page, page_size


class SuperAdminDoctorPerformanceBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "doctor_performance.view"
    http_method_names = ["get", "head", "options"]

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminDoctorPerformanceOverviewView(SuperAdminDoctorPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(doctor_performance_admin.overview_payload(request.query_params))


class SuperAdminDoctorPerformanceTrendsView(SuperAdminDoctorPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(doctor_performance_admin.trends_payload(request.query_params))


class SuperAdminDoctorPerformanceDoctorListView(SuperAdminDoctorPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(doctor_performance_admin.doctors_payload(request.query_params, page, page_size))


class SuperAdminDoctorPerformanceDoctorDetailView(SuperAdminDoctorPerformanceBaseView):
    def get(self, request, doctor_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        doctor_row = doctor_performance_admin.get_doctor(doctor_id)
        if doctor_row is None:
            return Response({"error": "Doctor not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(doctor_performance_admin.doctor_detail_payload(doctor_row, request.query_params))


class SuperAdminDoctorPerformanceFiltersView(SuperAdminDoctorPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(doctor_performance_admin.filters_payload())
