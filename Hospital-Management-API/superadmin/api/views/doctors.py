"""Super Admin doctor management APIs."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from doctor.models import doctor
from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import doctor_admin


class SuperAdminDoctorBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "doctor.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None

    def get_doctor(self, doctor_id):
        return (
            doctor.objects.select_related(
                "user", "address", "registration", "government_ids", "kyc_status", "assigned_reviewer"
            )
            .prefetch_related("document_versions", "education", "memberships")
            .filter(id=doctor_id)
            .first()
        )


class SuperAdminDoctorListView(SuperAdminDoctorBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        qs = doctor_admin.doctor_queryset(request.query_params)
        page = max(int(request.query_params.get("page") or 1), 1)
        page_size = min(max(int(request.query_params.get("page_size") or 20), 1), 100)
        total = qs.count()
        start = (page - 1) * page_size
        rows = [doctor_admin.serialize_list_row(row) for row in qs[start : start + page_size]]
        return Response(
            {
                "count": total,
                "page": page,
                "page_size": page_size,
                "results": rows,
                "counts": doctor_admin.live_counts(request.query_params),
            }
        )


class SuperAdminDoctorCountsView(SuperAdminDoctorBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        return Response(doctor_admin.live_counts(request.query_params))


class SuperAdminDoctorDetailView(SuperAdminDoctorBaseView):
    def get(self, request, doctor_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        return Response(doctor_admin.serialize_detail(row))

    def delete(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.approve")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.delete_application(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "deleted"})


class SuperAdminDoctorLegacyDocumentView(SuperAdminDoctorBaseView):
    def get(self, request, doctor_id, kind):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        action = "download" if request.query_params.get("download") == "1" else "preview"
        try:
            return doctor_admin.stream_legacy_document(
                row,
                kind,
                request.user,
                action=action,
                education_id=request.query_params.get("education_id"),
            )
        except Exception:
            return Response({"error": "Document not found."}, status=404)


class SuperAdminDoctorMembershipDocumentView(SuperAdminDoctorBaseView):
    def get(self, request, doctor_id, membership_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        action = "download" if request.query_params.get("download") == "1" else "preview"
        try:
            return doctor_admin.stream_membership_document(row, membership_id, request.user, action=action)
        except Exception:
            return Response({"error": "Document not found."}, status=404)


class SuperAdminDoctorDocumentView(SuperAdminDoctorBaseView):
    def get(self, request, doctor_id, document_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        action = "download" if request.query_params.get("download") == "1" else "preview"
        try:
            return doctor_admin.stream_document(row, document_id, request.user, action=action)
        except Exception:
            return Response({"error": "Document not found."}, status=404)


class SuperAdminDoctorNoteView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.verify_kyc")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        note = (request.data.get("note") or "").strip()
        if not note:
            return Response({"error": "Note is required."}, status=400)
        item = doctor_admin.add_note(row, request.user, note)
        return Response({"id": str(item.id), "note": item.note}, status=201)


class SuperAdminDoctorAssignView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.verify_kyc")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.assign_reviewer(row, request.user, request.data.get("reviewer_id") or request.user.id)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "assigned"})


class SuperAdminDoctorDocumentReviewView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id, document_id):
        denied = self.deny_if_missing(request, "doctor.verify_kyc")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.review_document(
                row,
                request.user,
                document_id,
                request.data.get("status"),
                request.data.get("reason") or "",
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "updated"})


class SuperAdminDoctorCorrectionView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.verify_kyc")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.request_correction(row, request.user, (request.data.get("note") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "correction_requested"})


class SuperAdminDoctorApproveView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.approve")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.approve_doctor(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "approved"})


class SuperAdminDoctorDeactivateView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.approve")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.deactivate_doctor(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "deactivated"})


class SuperAdminDoctorRejectView(SuperAdminDoctorBaseView):
    def post(self, request, doctor_id):
        denied = self.deny_if_missing(request, "doctor.approve")
        if denied:
            return denied
        row = self.get_doctor(doctor_id)
        if row is None:
            return Response({"error": "Doctor not found."}, status=404)
        try:
            doctor_admin.reject_doctor(row, request.user, (request.data.get("reason") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "rejected"})
