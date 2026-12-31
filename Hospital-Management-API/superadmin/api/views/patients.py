"""Super Admin patient growth and acquisition APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import patient_admin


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


class SuperAdminPatientBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "patient.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None


class SuperAdminPatientOverviewView(SuperAdminPatientBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(patient_admin.overview_payload())


class SuperAdminPatientListView(SuperAdminPatientBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        accounts = patient_admin.filtered_accounts(request.query_params)
        rows = [patient_admin.serialize_directory_row(account) for account in accounts]
        payload = patient_admin.paginate(rows, page, page_size)
        payload["counts"] = patient_admin.overview_payload()
        return Response(payload)


class SuperAdminPatientDetailView(SuperAdminPatientBaseView):
    def get(self, request, account_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        account = patient_admin.get_account(account_id)
        if account is None:
            return Response({"error": "Patient account not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(patient_admin.serialize_detail(account, actor=request.user))


class SuperAdminPatientGeographyView(SuperAdminPatientBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(patient_admin.geography_payload(request.query_params))


class SuperAdminPatientDoctorListView(SuperAdminPatientBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = patient_admin.doctor_acquisition_rows(request.query_params)
        return Response(patient_admin.paginate(rows, page, page_size))


class SuperAdminPatientDoctorDetailView(SuperAdminPatientBaseView):
    def get(self, request, doctor_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        doctor_profile = patient_admin.get_doctor(doctor_id)
        if doctor_profile is None:
            return Response({"error": "Doctor not found."}, status=status.HTTP_404_NOT_FOUND)
        payload = patient_admin.doctor_detail_payload(doctor_profile, request.query_params)
        page, page_size = _page_params(request.query_params)
        paged = patient_admin.paginate(payload["patients"], page, page_size)
        payload["patients"] = paged["results"]
        payload["count"] = paged["count"]
        payload["page"] = paged["page"]
        payload["page_size"] = paged["page_size"]
        return Response(payload)


class SuperAdminPatientClinicListView(SuperAdminPatientBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        page, page_size = _page_params(request.query_params)
        rows = patient_admin.clinic_acquisition_rows(request.query_params)
        return Response(patient_admin.paginate(rows, page, page_size))
