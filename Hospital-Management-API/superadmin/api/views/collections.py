"""Super Admin read-only sample collection monitoring APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import collection_admin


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


class SuperAdminCollectionBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "collection.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminCollectionOverviewView(SuperAdminCollectionBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(collection_admin.overview_payload(request.query_params))


class SuperAdminCollectionHomeListView(SuperAdminCollectionBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = [
            collection_admin.serialize_collection(row)
            for row in collection_admin.filtered_collections(request.query_params)
        ]
        return Response(collection_admin.paginate(rows, page, page_size))


class SuperAdminCollectionHomeDetailView(SuperAdminCollectionBaseView):
    def get(self, request, collection_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        collection = collection_admin.get_collection(collection_id)
        if collection is None:
            return Response({"error": "Home collection not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(collection_admin.collection_detail_payload(collection))


class SuperAdminCollectionVisitListView(SuperAdminCollectionBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = [
            collection_admin.serialize_visit(row)
            for row in collection_admin.filtered_visits(request.query_params)
        ]
        return Response(collection_admin.paginate(rows, page, page_size))


class SuperAdminCollectionVisitDetailView(SuperAdminCollectionBaseView):
    def get(self, request, visit_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        visit = collection_admin.get_visit(visit_id)
        if visit is None:
            return Response({"error": "Lab visit not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(collection_admin.visit_detail_payload(visit))


class SuperAdminCollectionSampleListView(SuperAdminCollectionBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(collection_admin.paginate(collection_admin.sample_rows(request.query_params), page, page_size))


class SuperAdminCollectionLabListView(SuperAdminCollectionBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        return Response(collection_admin.paginate(collection_admin.lab_rows(request.query_params), page, page_size))


class SuperAdminCollectionLabDetailView(SuperAdminCollectionBaseView):
    def get(self, request, lab_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = collection_admin.lab_detail_payload(lab_id, request.query_params)
        if payload is None:
            return Response({"error": "Laboratory not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(payload)


class SuperAdminCollectionExceptionsView(SuperAdminCollectionBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        payload = collection_admin.exceptions_payload(request.query_params)
        if payload.get("queue"):
            page, page_size = _page_params(request.query_params)
            paged = collection_admin.paginate(payload["results"], page, page_size)
            payload.update(paged)
        return Response(payload)
