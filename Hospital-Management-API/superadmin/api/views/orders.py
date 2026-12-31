"""Super Admin diagnostic order monitoring APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import order_admin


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


class SuperAdminOrderBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "diagnostic_order.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminOrderOverviewView(SuperAdminOrderBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(order_admin.overview_payload(request.query_params))


class SuperAdminOrderListView(SuperAdminOrderBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        orders = order_admin.filtered_orders(request.query_params)
        rows = [order_admin.serialize_list_row(order) for order in orders]
        return Response(order_admin.paginate(rows, page, page_size))


class SuperAdminOrderLookupView(SuperAdminOrderBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(order_admin.lookup_payload(request.query_params, actor=request.user))


class SuperAdminOrderPendingActionsView(SuperAdminOrderBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = order_admin.pending_actions_payload(request.query_params)
        if payload.get("queue"):
            page, page_size = _page_params(request.query_params)
            paged = order_admin.paginate(payload["results"], page, page_size)
            payload.update(paged)
        return Response(payload)


class SuperAdminOrderLabListView(SuperAdminOrderBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = order_admin.lab_monitoring_rows(request.query_params)
        return Response(order_admin.paginate(rows, page, page_size))


class SuperAdminOrderLabDetailView(SuperAdminOrderBaseView):
    def get(self, request, lab_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = order_admin.lab_detail_payload(lab_id, request.query_params)
        if payload is None:
            return Response({"error": "Laboratory not found."}, status=status.HTTP_404_NOT_FOUND)
        page, page_size = _page_params(request.query_params)
        paged = order_admin.paginate(payload.get("orders") or [], page, page_size)
        payload["orders"] = paged["results"]
        payload["count"] = paged["count"]
        payload["page"] = paged["page"]
        payload["page_size"] = paged["page_size"]
        return Response(payload)


class SuperAdminOrderDetailView(SuperAdminOrderBaseView):
    def get(self, request, order_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        order = order_admin.get_order(order_id)
        if order is None:
            return Response({"error": "Order not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(order_admin.serialize_detail(order, actor=request.user))
