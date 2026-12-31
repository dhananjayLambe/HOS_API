"""Super Admin read-only routing control room APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import routing_admin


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


class SuperAdminAssignmentBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "routing.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminAssignmentOverviewView(SuperAdminAssignmentBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(routing_admin.overview_payload(request.query_params))


class SuperAdminAssignmentRunListView(SuperAdminAssignmentBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = [routing_admin.serialize_run_row(run) for run in routing_admin.filtered_runs(request.query_params)]
        return Response(routing_admin.paginate(rows, page, page_size))


class SuperAdminAssignmentRunDetailView(SuperAdminAssignmentBaseView):
    def get(self, request, run_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        run = routing_admin.get_run(run_id)
        if run is None:
            return Response({"error": "Routing run not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(routing_admin.run_detail_payload(run))


class SuperAdminAssignmentPincodeListView(SuperAdminAssignmentBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(routing_admin.paginate(routing_admin.pincode_rows(request.query_params), page, page_size))


class SuperAdminAssignmentPincodeDetailView(SuperAdminAssignmentBaseView):
    def get(self, request, code):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = routing_admin.pincode_detail_payload(code, request.query_params)
        if payload is None:
            return Response({"error": "Pincode not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(payload)


class SuperAdminAssignmentLabListView(SuperAdminAssignmentBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(routing_admin.paginate(routing_admin.lab_rows(request.query_params), page, page_size))


class SuperAdminAssignmentLabDetailView(SuperAdminAssignmentBaseView):
    def get(self, request, lab_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = routing_admin.lab_detail_payload(lab_id, request.query_params)
        if payload is None:
            return Response({"error": "Laboratory not found."}, status=status.HTTP_404_NOT_FOUND)
        page, page_size = _page_params(request.query_params)
        paged = routing_admin.paginate(payload.get("runs") or [], page, page_size)
        payload["runs"] = paged["results"]
        payload["count"] = paged["count"]
        payload["page"] = paged["page"]
        payload["page_size"] = paged["page_size"]
        return Response(payload)


class SuperAdminAssignmentExceptionsView(SuperAdminAssignmentBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = routing_admin.exceptions_payload(request.query_params)
        if payload.get("queue"):
            page, page_size = _page_params(request.query_params)
            paged = routing_admin.paginate(payload["results"], page, page_size)
            payload.update(paged)
        return Response(payload)
