import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function orderApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type SuperAdminOrderRow = {
  id: string;
  order_number: string;
  created_at: string | null;
  patient_name: string | null;
  patient_id: string | null;
  patient_relation: string | null;
  mobile: string | null;
  doctor_name: string | null;
  clinic_name: string | null;
  lab_name: string | null;
  lab_id: string | null;
  branch_name: string | null;
  branch_code: string | null;
  test_count: number;
  test_names: string[];
  collection_mode: string | null;
  order_status: string;
  routing_status: string;
  assignment_status: string | null;
  collection_status: string | null;
  report_status: string;
  last_update: string | null;
  source: string | null;
  report_overdue: boolean;
  processing_overdue: boolean;
};

export type SuperAdminOrderOverview = {
  total_orders: number;
  created: number;
  confirmed: number;
  awaiting_assignment: number;
  assigned: number;
  pending_lab_acceptance: number;
  sample_collection_pending: number;
  in_processing: number;
  reports_ready: number;
  partially_completed: number;
  completed: number;
  cancelled: number;
  lab_summary: Array<{ id: string; name: string; total: number; processing: number; completed: number; pending: number }>;
};

export type SuperAdminOrderLookupMatch = {
  account_id: string;
  name: string | null;
  patient_id: string | null;
  mobile: string | null;
  total_orders: number;
  active_orders: number;
};

export type SuperAdminOrderLookup = {
  matches: SuperAdminOrderLookupMatch[];
  account: SuperAdminOrderLookupMatch | null;
  orders: SuperAdminOrderRow[];
};

export type SuperAdminOrderDetail = SuperAdminOrderRow & {
  support_sentence: string;
  final_amount: string;
  total_amount_snapshot: string;
  patient_agreed_to_booking: boolean;
  patient_agreed_at: string | null;
  patient_agreed_amount: string | null;
  booking_info_source: string | null;
  accepted_by_lab: boolean;
  accepted_at: string | null;
  price_snapshots: Array<{ name: string; price_snapshot: string; line_type: string }>;
  timeline: Array<{ key: string; label: string; at: string | null; detail: string | null; actor: string | null }>;
  tests: Array<{
    id: string;
    name: string | null;
    line_status: string;
    execution_status: string | null;
    report_status: string;
    delivery_status: string | null;
    ready_at: string | null;
    delivered_at: string | null;
    revision_number: number | null;
    rejection_reason: string | null;
  }>;
  collection: Record<string, unknown> | null;
  lab_contact: {
    lab_id: string | null;
    lab_name: string | null;
    lab_phone: string | null;
    branch_name: string | null;
    branch_code: string | null;
    href: string | null;
    address: { address_line_1?: string; city?: string; state?: string; pincode?: string } | null;
  } | null;
  communications: Array<{
    channel: string;
    status: string;
    sent_at: string | null;
    delivered_at: string | null;
    viewed_at: string | null;
    failure_reason: string | null;
  }>;
  exceptions: Array<{ type: string; reason: string | null }>;
  tat_hours: number | null;
  call_href: string | null;
};

export type SuperAdminOrderLabRow = {
  id: string;
  name: string;
  total: number;
  pending_acceptance: number;
  processing: number;
  completed: number;
  rejected: number;
  report_overdue: number;
  avg_acceptance_hours: number | null;
  avg_collection_hours: number | null;
  avg_report_hours: number | null;
  branches: Array<{ id: string; name: string; code: string; total: number; completed: number; pending: number }>;
};

export type SuperAdminOrderLabDetail = SuperAdminOrderLabRow & {
  phone: string | null;
  count: number;
  page: number;
  page_size: number;
  orders: SuperAdminOrderRow[];
};

export type PagedOrders<T> = {
  count: number;
  page: number;
  page_size: number;
  results: T[];
};

export type PendingActionsPayload = {
  queues: Record<string, number>;
  queue?: string;
  results: SuperAdminOrderRow[];
  count?: number;
  page?: number;
  page_size?: number;
};

export async function fetchSuperAdminOrderOverview(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminOrderOverview>("superadmin/orders/overview/", { params });
  return data;
}

export async function fetchSuperAdminOrders(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedOrders<SuperAdminOrderRow>>("superadmin/orders/", { params });
  return data;
}

export async function fetchSuperAdminOrderLookup(params: { mobile?: string; account_id?: string }) {
  const { data } = await backendAxiosClient.get<SuperAdminOrderLookup>("superadmin/orders/lookup/", { params });
  return data;
}

export async function fetchSuperAdminOrder(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminOrderDetail>(`superadmin/orders/${id}/`);
  return data;
}

export async function fetchSuperAdminOrderLabs(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<PagedOrders<SuperAdminOrderLabRow>>("superadmin/orders/labs/", { params });
  return data;
}

export async function fetchSuperAdminOrderLab(id: string, params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminOrderLabDetail>(`superadmin/orders/labs/${id}/`, { params });
  return data;
}

export async function fetchSuperAdminPendingActions(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<PendingActionsPayload>("superadmin/orders/pending-actions/", { params });
  return data;
}
