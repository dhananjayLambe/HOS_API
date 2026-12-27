"""PATCH/DELETE booking address for a pending lab order assignment."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from labs.api.permissions import IsLabAdminUser
from labs.api.serializers.lab_orders_list import LabOrderListItemSerializer, dto_to_representation
from labs.api.services.lab_order_booking_address import (
    BookingAddressError,
    delete_booking_address,
    save_booking_address,
)
from labs.api.services.lab_orders_list_service import base_assignments_queryset, build_row_dtos
from labs.api.services.lab_session_resolver import LabSessionDenied, require_lab_operational_access
from labs.services.workflow_transitions import AssignmentNotFoundError, get_assignment_for_lab_user


def _assignment_row_response(lab_user, assignment_id):
    assignment = (
        base_assignments_queryset(lab_user)
        .filter(pk=assignment_id)
        .first()
    )
    row = build_row_dtos([assignment])[0]
    data = LabOrderListItemSerializer(dto_to_representation(row)).data
    return Response(data, status=status.HTTP_200_OK)


def _pending_assignment_or_error(request, assignment_id):
    resolved = require_lab_operational_access(request)
    if isinstance(resolved, LabSessionDenied):
        return resolved.response, None

    try:
        get_assignment_for_lab_user(assignment_id, resolved.lab_user)
    except AssignmentNotFoundError:
        return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND), None

    assignment = (
        base_assignments_queryset(resolved.lab_user)
        .filter(pk=assignment_id)
        .first()
    )
    if assignment is None:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND), None
    return None, (resolved, assignment)


def patch_assignment_booking_address(request, assignment_id):
    """Shared PATCH handler for assignment detail and nested booking-address routes."""
    resolved = require_lab_operational_access(request)
    if isinstance(resolved, LabSessionDenied):
        return resolved.response

    try:
        get_assignment_for_lab_user(assignment_id, resolved.lab_user)
    except AssignmentNotFoundError:
        return Response({"detail": "Assignment not found."}, status=status.HTTP_404_NOT_FOUND)

    assignment = (
        base_assignments_queryset(resolved.lab_user)
        .filter(pk=assignment_id)
        .first()
    )
    if assignment is None:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    payload = request.data if isinstance(request.data, dict) else {}
    try:
        save_booking_address(assignment, payload)
    except BookingAddressError as exc:
        return Response({"detail": exc.message}, status=exc.status_code)

    assignment = (
        base_assignments_queryset(resolved.lab_user)
        .filter(pk=assignment_id)
        .first()
    )
    row = build_row_dtos([assignment])[0]
    data = LabOrderListItemSerializer(dto_to_representation(row)).data
    return Response(data, status=status.HTTP_200_OK)


class LabOrderBookingAddressView(APIView):
    permission_classes = [IsAuthenticated, IsLabAdminUser]

    def patch(self, request, assignment_id):
        return patch_assignment_booking_address(request, assignment_id)


class LabOrderBookingAddressDeleteView(APIView):
    permission_classes = [IsAuthenticated, IsLabAdminUser]

    def delete(self, request, assignment_id, patient_address_id):
        error, context = _pending_assignment_or_error(request, assignment_id)
        if error is not None:
            return error
        resolved, assignment = context
        try:
            delete_booking_address(assignment, patient_address_id)
        except BookingAddressError as exc:
            return Response({"detail": exc.message}, status=exc.status_code)
        return _assignment_row_response(resolved.lab_user, assignment_id)
