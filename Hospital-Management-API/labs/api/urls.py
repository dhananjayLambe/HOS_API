from django.urls import include, path
from rest_framework.routers import DefaultRouter

from labs.api.views.lab_onboarding import LabOnboardingView
from labs.api.views.home_collections import (
    HomeCollectionAssignView,
    HomeCollectionCollectView,
    HomeCollectionFailView,
    HomeCollectionRetryView,
    HomeCollectionStartView,
    HomeCollectionsListView,
    HomeCollectionsSummaryView,
    PhlebotomistsListView,
)
from labs.api.views.lab_order_booking import LabOrderBookingView
from labs.api.views.lab_order_booking_address import (
    LabOrderBookingAddressDeleteView,
    LabOrderBookingAddressView,
)
from labs.api.views.lab_order_booking_slot import LabOrderBookingSlotView
from labs.api.views.lab_order_workflow import LabOrderAcceptView, LabOrderRejectView
from labs.api.views.lab_orders import LabOrderAssignmentDetailView, LabOrdersListView
from labs.api.views.lab_owner_dashboard import LabOwnerDashboardBusinessView, LabOwnerDashboardSummaryView
from labs.api.views.lab_session import LabSessionView
from labs.api.views.pricing_catalog import (
    PricingCatalogSummaryView,
    PricingPackagesListView,
    PricingServicesListView,
)
from labs.api.views.visit_appointments import (
    VisitAppointmentCheckInView,
    VisitAppointmentCompleteView,
    VisitAppointmentConfirmView,
    VisitAppointmentNoShowView,
    VisitAppointmentRescheduleView,
    VisitAppointmentsListView,
    VisitAppointmentsSummaryView,
)

router = DefaultRouter()

urlpatterns = [
    path("", include(router.urls)),
    path("investigations/", include("labs.api.investigation_urls")),
    path("onboarding/", LabOnboardingView.as_view(), name="lab-onboarding"),
    path("me/", LabSessionView.as_view(), name="lab-session-me"),
    path("dashboard/owner-summary/", LabOwnerDashboardSummaryView.as_view(), name="lab-owner-dashboard-summary"),
    path("dashboard/owner-business/", LabOwnerDashboardBusinessView.as_view(), name="lab-owner-dashboard-business"),
    path("orders/", LabOrdersListView.as_view(), name="lab-orders-list"),
    path(
        "orders/assignments/<uuid:assignment_id>/",
        LabOrderAssignmentDetailView.as_view(),
        name="lab-order-assignment-detail",
    ),
    path(
        "orders/assignments/<uuid:assignment_id>/booking-address/",
        LabOrderBookingAddressView.as_view(),
        name="lab-order-booking-address",
    ),
    path(
        "orders/assignments/<uuid:assignment_id>/booking-address/<uuid:patient_address_id>/",
        LabOrderBookingAddressDeleteView.as_view(),
        name="lab-order-booking-address-delete",
    ),
    path(
        "orders/assignments/<uuid:assignment_id>/booking-slot/",
        LabOrderBookingSlotView.as_view(),
        name="lab-order-booking-slot",
    ),
    path(
        "orders/<uuid:assignment_id>/booking/",
        LabOrderBookingView.as_view(),
        name="lab-order-booking",
    ),
    path(
        "orders/<uuid:assignment_id>/accept/",
        LabOrderAcceptView.as_view(),
        name="lab-order-accept",
    ),
    path(
        "orders/<uuid:assignment_id>/reject/",
        LabOrderRejectView.as_view(),
        name="lab-order-reject",
    ),
    path(
        "home-collections/",
        HomeCollectionsListView.as_view(),
        name="lab-home-collections-list",
    ),
    path(
        "home-collections/summary/",
        HomeCollectionsSummaryView.as_view(),
        name="lab-home-collections-summary",
    ),
    path(
        "phlebotomists/",
        PhlebotomistsListView.as_view(),
        name="lab-phlebotomists-list",
    ),
    path(
        "home-collections/<uuid:collection_id>/assign/",
        HomeCollectionAssignView.as_view(),
        name="lab-home-collection-assign",
    ),
    path(
        "home-collections/<uuid:collection_id>/start/",
        HomeCollectionStartView.as_view(),
        name="lab-home-collection-start",
    ),
    path(
        "home-collections/<uuid:collection_id>/collect/",
        HomeCollectionCollectView.as_view(),
        name="lab-home-collection-collect",
    ),
    path(
        "home-collections/<uuid:collection_id>/fail/",
        HomeCollectionFailView.as_view(),
        name="lab-home-collection-fail",
    ),
    path(
        "home-collections/<uuid:collection_id>/retry/",
        HomeCollectionRetryView.as_view(),
        name="lab-home-collection-retry",
    ),
    path(
        "pricing/summary/",
        PricingCatalogSummaryView.as_view(),
        name="lab-pricing-summary",
    ),
    path(
        "pricing/services/",
        PricingServicesListView.as_view(),
        name="lab-pricing-services-list",
    ),
    path(
        "pricing/packages/",
        PricingPackagesListView.as_view(),
        name="lab-pricing-packages-list",
    ),
    path(
        "visit-appointments/summary/",
        VisitAppointmentsSummaryView.as_view(),
        name="lab-visit-appointments-summary",
    ),
    path(
        "visit-appointments/",
        VisitAppointmentsListView.as_view(),
        name="lab-visit-appointments-list",
    ),
    path(
        "visit-appointments/<uuid:visit_id>/confirm/",
        VisitAppointmentConfirmView.as_view(),
        name="lab-visit-appointment-confirm",
    ),
    path(
        "visit-appointments/<uuid:visit_id>/check-in/",
        VisitAppointmentCheckInView.as_view(),
        name="lab-visit-appointment-check-in",
    ),
    path(
        "visit-appointments/<uuid:visit_id>/complete/",
        VisitAppointmentCompleteView.as_view(),
        name="lab-visit-appointment-complete",
    ),
    path(
        "visit-appointments/<uuid:visit_id>/no-show/",
        VisitAppointmentNoShowView.as_view(),
        name="lab-visit-appointment-no-show",
    ),
    path(
        "visit-appointments/<uuid:visit_id>/reschedule/",
        VisitAppointmentRescheduleView.as_view(),
        name="lab-visit-appointment-reschedule",
    ),
]
