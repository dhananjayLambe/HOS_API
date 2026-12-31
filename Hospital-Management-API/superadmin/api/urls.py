from django.urls import path

from superadmin.api.views import (
    SuperAdminModuleView,
    SuperAdminNavigationView,
    SuperAdminOverviewView,
    SuperAdminSessionView,
)
from superadmin.api.views.doctors import (
    SuperAdminDoctorApproveView,
    SuperAdminDoctorAssignView,
    SuperAdminDoctorCorrectionView,
    SuperAdminDoctorCountsView,
    SuperAdminDoctorDeactivateView,
    SuperAdminDoctorDetailView,
    SuperAdminDoctorDocumentReviewView,
    SuperAdminDoctorDocumentView,
    SuperAdminDoctorLegacyDocumentView,
    SuperAdminDoctorListView,
    SuperAdminDoctorMembershipDocumentView,
    SuperAdminDoctorNoteView,
    SuperAdminDoctorRejectView,
)

urlpatterns = [
    path("me/", SuperAdminSessionView.as_view(), name="superadmin-session-me"),
    path("navigation/", SuperAdminNavigationView.as_view(), name="superadmin-navigation"),
    path("overview/", SuperAdminOverviewView.as_view(), name="superadmin-overview"),
    path("modules/<slug:module>/", SuperAdminModuleView.as_view(), name="superadmin-module"),
    path("doctors/", SuperAdminDoctorListView.as_view(), name="superadmin-doctors"),
    path("doctors/counts/", SuperAdminDoctorCountsView.as_view(), name="superadmin-doctor-counts"),
    path("doctors/<uuid:doctor_id>/", SuperAdminDoctorDetailView.as_view(), name="superadmin-doctor-detail"),
    path(
        "doctors/<uuid:doctor_id>/documents/<uuid:document_id>/",
        SuperAdminDoctorDocumentView.as_view(),
        name="superadmin-doctor-document",
    ),
    path(
        "doctors/<uuid:doctor_id>/legacy-documents/<slug:kind>/",
        SuperAdminDoctorLegacyDocumentView.as_view(),
        name="superadmin-doctor-legacy-document",
    ),
    path(
        "doctors/<uuid:doctor_id>/membership-documents/<uuid:membership_id>/",
        SuperAdminDoctorMembershipDocumentView.as_view(),
        name="superadmin-doctor-membership-document",
    ),
    path("doctors/<uuid:doctor_id>/notes/", SuperAdminDoctorNoteView.as_view(), name="superadmin-doctor-notes"),
    path("doctors/<uuid:doctor_id>/assign/", SuperAdminDoctorAssignView.as_view(), name="superadmin-doctor-assign"),
    path(
        "doctors/<uuid:doctor_id>/documents/<uuid:document_id>/review/",
        SuperAdminDoctorDocumentReviewView.as_view(),
        name="superadmin-doctor-document-review",
    ),
    path(
        "doctors/<uuid:doctor_id>/correction/",
        SuperAdminDoctorCorrectionView.as_view(),
        name="superadmin-doctor-correction",
    ),
    path("doctors/<uuid:doctor_id>/approve/", SuperAdminDoctorApproveView.as_view(), name="superadmin-doctor-approve"),
    path("doctors/<uuid:doctor_id>/reject/", SuperAdminDoctorRejectView.as_view(), name="superadmin-doctor-reject"),
    path(
        "doctors/<uuid:doctor_id>/deactivate/",
        SuperAdminDoctorDeactivateView.as_view(),
        name="superadmin-doctor-deactivate",
    ),
]
