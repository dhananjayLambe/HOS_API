"""Super Admin read-only test execution and report monitoring APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import report_admin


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


class SuperAdminReportBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "report.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminReportOverviewView(SuperAdminReportBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(report_admin.overview_payload(request.query_params))


class SuperAdminExecutionListView(SuperAdminReportBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = [report_admin.serialize_execution(row) for row in report_admin.filtered_executions(request.query_params)]
        return Response(report_admin.paginate(rows, page, page_size))


class SuperAdminExecutionDetailView(SuperAdminReportBaseView):
    def get(self, request, execution_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        execution = report_admin.get_execution(execution_id)
        if execution is None:
            return Response({"error": "Test execution not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(report_admin.execution_detail_payload(execution))


class SuperAdminReportListView(SuperAdminReportBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = [report_admin.serialize_report(row) for row in report_admin.filtered_reports(request.query_params)]
        return Response(report_admin.paginate(rows, page, page_size))


class SuperAdminReportDetailView(SuperAdminReportBaseView):
    def get(self, request, report_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        report = report_admin.get_report(report_id)
        if report is None:
            return Response({"error": "Report not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(report_admin.report_detail_payload(report))


class SuperAdminReportDeliveryListView(SuperAdminReportBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = [report_admin.serialize_delivery(row) for row in report_admin.filtered_deliveries(request.query_params)]
        return Response(report_admin.paginate(rows, page, page_size))


class SuperAdminReportExceptionsView(SuperAdminReportBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = report_admin.exceptions_payload(request.query_params)
        if payload.get("queue"):
            page, page_size = _page_params(request.query_params)
            paged = report_admin.paginate(payload["results"], page, page_size)
            payload.update(paged)
        return Response(payload)
