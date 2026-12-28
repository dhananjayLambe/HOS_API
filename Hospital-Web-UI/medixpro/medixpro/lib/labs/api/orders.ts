"use client";

import { backendAxiosClient } from "@/lib/axiosClient";
import type {
  LabBookingAddressWrite,
  LabBookingConfirmationWrite,
  LabBookingSlotWrite,
  LabOrderListItem,
  LabOrderWorkflowResponse,
  LabOrdersListResponse,
} from "@/lib/labs/api/orders-types";
import { buildLabOrdersQueryParams, type LabOrdersQueryInput } from "@/lib/labs/orders/build-lab-orders-query";

export type {
  LabOrderListItem,
  LabOrderWorkflowResponse,
  LabOrdersListResponse,
} from "@/lib/labs/api/orders-types";

export async function fetchLabOrdersList(
  input: LabOrdersQueryInput,
  options?: { signal?: AbortSignal },
): Promise<LabOrdersListResponse> {
  const { data } = await backendAxiosClient.get<LabOrdersListResponse>("labs/orders/", {
    params: buildLabOrdersQueryParams(input),
    signal: options?.signal,
  });
  return data;
}

export async function acceptLabOrder(assignmentId: string): Promise<LabOrderWorkflowResponse> {
  const { data } = await backendAxiosClient.post<LabOrderWorkflowResponse>(
    `labs/orders/${assignmentId}/accept/`,
  );
  return data;
}

export async function rejectLabOrder(
  assignmentId: string,
  reason: string,
): Promise<LabOrderWorkflowResponse> {
  const { data } = await backendAxiosClient.post<LabOrderWorkflowResponse>(
    `labs/orders/${assignmentId}/reject/`,
    { reason },
  );
  return data;
}

/** PATCH /api/labs/orders/assignments/<id>/booking-address/ — pending assignments only. */
export async function patchLabOrderBookingAddress(
  assignmentId: string,
  payload: LabBookingAddressWrite,
): Promise<LabOrderListItem> {
  const { data } = await backendAxiosClient.patch<LabOrderListItem>(
    `labs/orders/assignments/${encodeURIComponent(assignmentId)}/booking-address/`,
    payload,
  );
  return data;
}

/** PATCH /api/labs/orders/assignments/<id>/booking-slot/ — add or update pending/accepted slot. */
export async function patchLabOrderBookingSlot(
  assignmentId: string,
  payload: LabBookingSlotWrite,
): Promise<LabOrderListItem> {
  const { data } = await backendAxiosClient.patch<LabOrderListItem>(
    `labs/orders/assignments/${encodeURIComponent(assignmentId)}/booking-slot/`,
    payload,
  );
  return data;
}

/** DELETE /api/labs/orders/assignments/<id>/booking-slot/ — pending or accepted. */
export async function deleteLabOrderBookingSlot(assignmentId: string): Promise<LabOrderListItem> {
  const { data } = await backendAxiosClient.delete<LabOrderListItem>(
    `labs/orders/assignments/${encodeURIComponent(assignmentId)}/booking-slot/`,
  );
  return data;
}

/** PATCH /api/labs/orders/<id>/booking/ — pending patient confirmation of the collected amount. */
export async function patchLabOrderBookingConfirmation(
  assignmentId: string,
  payload: LabBookingConfirmationWrite,
): Promise<LabOrderListItem> {
  const { data } = await backendAxiosClient.patch<LabOrderListItem>(
    `labs/orders/${encodeURIComponent(assignmentId)}/booking/`,
    payload,
  );
  return data;
}

/** DELETE /api/labs/orders/assignments/<id>/booking-address/<patient_address_id>/ — pending only. */
export async function deleteLabOrderBookingAddress(
  assignmentId: string,
  patientAddressId: string,
): Promise<LabOrderListItem> {
  const { data } = await backendAxiosClient.delete<LabOrderListItem>(
    `labs/orders/assignments/${encodeURIComponent(assignmentId)}/booking-address/${encodeURIComponent(patientAddressId)}/`,
  );
  return data;
}
