"""Super Admin lab management APIs."""

from __future__ import annotations

import logging

from django.http import Http404
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from superadmin.api.permissions import IsSuperAdminUser
from superadmin.permissions.catalog import user_has_portal_permission
from superadmin.services import lab_admin

logger = logging.getLogger(__name__)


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


class SuperAdminLabBaseView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdminUser]
    required_permission = "lab.view"

    def deny_if_missing(self, request, permission=None):
        key = permission or self.required_permission
        if not user_has_portal_permission(request.user, key):
            return Response(
                {"error": "You do not have permission to access this Super Admin resource."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return None

    def get_organisation(self, organisation_id):
        return lab_admin.get_organisation(organisation_id)

    def get_branch(self, branch_id):
        return lab_admin.get_branch(branch_id)


class SuperAdminLabListView(SuperAdminLabBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        qs = lab_admin.organisation_queryset(request.query_params)
        page, page_size = _page_params(request.query_params)
        total = qs.count()
        start = (page - 1) * page_size
        rows = [lab_admin.serialize_org_list_row(row) for row in qs[start : start + page_size]]
        return Response(
            {
                "count": total,
                "page": page,
                "page_size": page_size,
                "results": rows,
                "counts": lab_admin.live_counts(request.query_params),
            }
        )


class SuperAdminLabDetailView(SuperAdminLabBaseView):
    def get(self, request, organisation_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        return Response(lab_admin.serialize_org_detail(row))


class SuperAdminLabApproveView(SuperAdminLabBaseView):
    def post(self, request, organisation_id):
        denied = self.deny_if_missing(request, "lab.approve")
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        try:
            lab_admin.approve_organisation(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "approved"})


class SuperAdminLabRejectView(SuperAdminLabBaseView):
    def post(self, request, organisation_id):
        denied = self.deny_if_missing(request, "lab.approve")
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        try:
            lab_admin.reject_organisation(row, request.user, (request.data.get("reason") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "rejected"})


class SuperAdminLabActivateView(SuperAdminLabBaseView):
    def post(self, request, organisation_id):
        denied = self.deny_if_missing(request, "lab.suspend")
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        try:
            lab_admin.activate_organisation(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "activated"})


class SuperAdminLabDeactivateView(SuperAdminLabBaseView):
    def post(self, request, organisation_id):
        denied = self.deny_if_missing(request, "lab.suspend")
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        try:
            lab_admin.deactivate_organisation(row, request.user, (request.data.get("reason") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "deactivated"})


class SuperAdminLabDocumentView(SuperAdminLabBaseView):
    def get(self, request, organisation_id, document_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        action = "download" if request.query_params.get("download") == "1" else "preview"
        try:
            return lab_admin.stream_document(row, document_id, action=action)
        except Http404:
            return Response({"error": "Document not found."}, status=404)
        except Exception:
            logger.exception("Unable to stream lab document %s", document_id)
            return Response({"error": "Document file could not be opened."}, status=404)


class SuperAdminLabDocumentReviewView(SuperAdminLabBaseView):
    def post(self, request, organisation_id, document_id):
        denied = self.deny_if_missing(request, "lab.verify_kyc")
        if denied:
            return denied
        row = self.get_organisation(organisation_id)
        if row is None:
            return Response({"error": "Lab not found."}, status=404)
        try:
            lab_admin.review_document(
                row,
                request.user,
                document_id,
                (request.data.get("status") or "").strip(),
                (request.data.get("reason") or "").strip(),
            )
        except Http404:
            return Response({"error": "Document not found."}, status=404)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "reviewed"})


class SuperAdminLabBranchListView(SuperAdminLabBaseView):
    def get(self, request):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        qs = lab_admin.branch_queryset(request.query_params)
        page, page_size = _page_params(request.query_params)
        total = qs.count()
        start = (page - 1) * page_size
        rows = [lab_admin.serialize_branch_list_row(row) for row in qs[start : start + page_size]]
        return Response({"count": total, "page": page, "page_size": page_size, "results": rows})


class SuperAdminLabBranchDetailView(SuperAdminLabBaseView):
    def get(self, request, branch_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        return Response(lab_admin.serialize_branch_detail(row))

    def patch(self, request, branch_id):
        denied = self.deny_if_missing(request, "lab.update")
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        try:
            return Response(lab_admin.update_branch_details(row, request.user, request.data))
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)


class SuperAdminLabBranchActivateView(SuperAdminLabBaseView):
    def post(self, request, branch_id):
        denied = self.deny_if_missing(request, "lab.suspend")
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        try:
            lab_admin.activate_branch(row, request.user)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "activated"})


class SuperAdminLabBranchDeactivateView(SuperAdminLabBaseView):
    def post(self, request, branch_id):
        denied = self.deny_if_missing(request, "lab.suspend")
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        try:
            lab_admin.deactivate_branch(row, request.user, (request.data.get("reason") or "").strip())
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        return Response({"status": "deactivated"})


class SuperAdminLabBranchPricingView(SuperAdminLabBaseView):
    def get(self, request, branch_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        return Response(lab_admin.branch_pricing_catalogue(row, request.query_params))

    def post(self, request, branch_id):
        denied = self.deny_if_missing(request, "lab.update")
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        try:
            return Response(lab_admin.update_branch_pricing(row, request.user, request.data))
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)


class SuperAdminLabBranchPricingHistoryView(SuperAdminLabBaseView):
    def get(self, request, branch_id, service_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        return Response(lab_admin.pricing_history_payload(row, service_id))


class SuperAdminLabBranchPricingTemplateView(SuperAdminLabBaseView):
    def get(self, request, branch_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        try:
            buffer = lab_admin.download_pricing_template(row)
        except Exception:
            logger.exception("Unable to build lab pricing template for branch %s", branch_id)
            return Response({"error": "Unable to download the pricing template."}, status=400)
        from django.http import FileResponse

        return FileResponse(
            buffer,
            as_attachment=True,
            filename=f"{row.branch_code}-pricing.xlsx",
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


class SuperAdminLabBranchPricingPreviewView(SuperAdminLabBaseView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, branch_id):
        denied = self.deny_if_missing(request, "lab.update")
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response({"error": "Upload an .xlsx or .csv pricing file."}, status=400)
        try:
            return Response(lab_admin.preview_pricing_import(row, uploaded))
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        except Exception:
            logger.exception("Lab pricing preview failed for branch %s", branch_id)
            return Response({"error": "Pricing preview failed. Check the file and try again."}, status=400)


class SuperAdminLabBranchPricingImportView(SuperAdminLabBaseView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, branch_id):
        denied = self.deny_if_missing(request, "lab.update")
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response({"error": "Upload an .xlsx or .csv pricing file."}, status=400)
        preview_ok = str(request.data.get("preview_ok") or "").lower() in {"1", "true", "yes"}
        try:
            return Response(
                lab_admin.confirm_pricing_import(
                    row,
                    request.user,
                    uploaded,
                    preview_ok=preview_ok,
                    file_hash=(request.data.get("file_hash") or "").strip() or None,
                )
            )
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        except Exception:
            logger.exception("Lab pricing import failed for branch %s", branch_id)
            return Response({"error": "Pricing import failed. Check the file and try again."}, status=400)


class SuperAdminLabBranchReadinessView(SuperAdminLabBaseView):
    def post(self, request, branch_id):
        denied = self.deny_if_missing(request)
        if denied:
            return denied
        row = self.get_branch(branch_id)
        if row is None:
            return Response({"error": "Branch not found."}, status=404)
        try:
            result = lab_admin.check_readiness(row, request.user, request.data)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=400)
        if not result.get("complete"):
            result["ready"] = False
        return Response(result)
