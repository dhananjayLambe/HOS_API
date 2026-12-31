"""Super Admin read-only lab performance APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import lab_performance_admin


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


class SuperAdminLabPerformanceBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "lab_performance.view"
    http_method_names = ["get", "head", "options"]

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminLabPerformanceOverviewView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(lab_performance_admin.overview_payload(request.query_params))


class SuperAdminLabPerformanceTrendsView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(lab_performance_admin.trends_payload(request.query_params))


class SuperAdminLabPerformanceLabListView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(lab_performance_admin.labs_payload(request.query_params, page, page_size))


class SuperAdminLabPerformanceLabDetailView(SuperAdminLabPerformanceBaseView):
    def get(self, request, lab_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        lab = lab_performance_admin.get_lab(lab_id)
        if lab is None:
            return Response({"error": "Lab not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(lab_performance_admin.lab_detail_payload(lab, request.query_params))


class SuperAdminLabPerformanceBranchListView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(lab_performance_admin.branches_payload(request.query_params, page, page_size))


class SuperAdminLabPerformanceBranchDetailView(SuperAdminLabPerformanceBaseView):
    def get(self, request, branch_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        branch = lab_performance_admin.get_branch(branch_id)
        if branch is None:
            return Response({"error": "Branch not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(lab_performance_admin.branch_detail_payload(branch, request.query_params))


class SuperAdminLabPerformanceOrderListView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(lab_performance_admin.orders_payload(request.query_params, page, page_size))


class SuperAdminLabPerformanceFinancialsView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(lab_performance_admin.financials_payload(request.query_params))


class SuperAdminLabPerformanceExceptionsView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(lab_performance_admin.exceptions_payload(request.query_params, page, page_size))


class SuperAdminLabPerformanceFiltersView(SuperAdminLabPerformanceBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(lab_performance_admin.filters_payload())
