import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function assignmentApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type ReasonRow = {
  code: string;
  label: string;
  count: number;
};

export type SuperAdminRoutingOverview = {
  routing_requests: number;
  unique_orders: number;
  routing_completed: number;
  assigned: number;
  completed_runs: number;
  no_match_found: number;
  failed: number;
  pending: number;
  assignment_pending: number;
  lab_accepted: number;
  lab_rejected: number;
  routing_not_started: number;
  unknown_pincode_runs: number;
  location_sources: Record<string, number>;
  no_match_reason_histogram: ReasonRow[];
  data_inconsistencies: {
    completed_without_winner: number;
    winner_without_completed: number;
  };
};

export type SuperAdminRoutingRunRow = {
  id: string;
  order_id: string | null;
  order_number: string | null;
  order_href: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  clinic_name: string | null;
  doctor_name: string | null;
  started_at: string | null;
  completed_at: string | null;
  failed_at: string | null;
  routing_status: string;
  order_routing_status: string | null;
  resolved_pincode: string | null;
  resolved_location_source: string | null;
  requested_collection_mode: string | null;
  selected_lab_name: string | null;
  selected_branch_name: string | null;
  routing_assignment_status: string | null;
  lab_assignment_status: string | null;
  lab_outcome: string | null;
  lab_rejection_reason: string | null;
  error_message: string | null;
  no_match_reasons: ReasonRow[];
  primary_no_match_reason: ReasonRow | null;
  reason_status: string;
  automatic_reroute?: boolean;
  reroute_note?: string;
};

export type SuperAdminRoutingSnapshot = {
  id: string;
  lab_name: string;
  branch_name: string;
  branch_code: string;
  is_eligible: boolean;
  ranking_position: number | null;
  estimated_price: string | null;
  estimated_tat_hours: number | null;
  distance_km: string | null;
  ineligibility_reasons: Array<{ code: string; label: string }>;
  missing_tests: Array<{ service_id: string | null; code: string | null; name: string | null }>;
  coverage: { coverage_type: string; explicit_pincode_match: boolean; service_area_count: number };
  decision: {
    recommendation_label: string;
    recommendation_confidence: string;
    distance_score: string;
    price_score: string;
    tat_score: string;
    quality_score: string;
    partner_score: string;
    final_score: string;
    decision_reason: string | null;
  } | null;
};

export type SuperAdminRoutingRunDetail = SuperAdminRoutingRunRow & {
  retry_count: number;
  no_match_summary: Record<string, unknown> | null;
  evaluated_branch_count: number | null;
  rejected_branch_count: number | null;
  reject_snapshots_persisted: number | null;
  reject_samples_capped: boolean;
  eligible_labs: SuperAdminRoutingSnapshot[];
  rejected_labs: SuperAdminRoutingSnapshot[];
  successful_run_rejects_recorded: boolean;
  winner: {
    lab_name: string;
    branch_name: string;
    assignment_status: string;
    assignment_reason: string | null;
  } | null;
  lab_assignment: {
    status: string;
    outcome: string | null;
    rejection_reason: string | null;
    branch_name: string;
  } | null;
  events: Array<{ id: string; event_type: string; source: string; created_at: string | null }>;
  automatic_reroute: boolean;
};

export type SuperAdminPincodeRow = {
  pincode: string;
  city: string | null;
  state: string | null;
  place_source: string | null;
  routing_requests: number;
  assigned: number;
  no_match_found: number;
  failed: number;
  location_sources: Record<string, number>;
  no_match_reason_histogram: ReasonRow[];
};

export type SuperAdminPincodeDetail = SuperAdminPincodeRow & {
  explicit_coverage: Array<{ branch_id: string; branch_name: string; lab_name: string; coverage_type: string }>;
  default_allow_branches: Array<{ branch_id: string; branch_name: string; lab_name: string; coverage_type: string }>;
  historical_snapshots: Array<{
    lab_name: string;
    branch_name: string;
    appearances: number;
    eligible_appearances: number;
    rejected_appearances: number;
  }>;
  runs: SuperAdminRoutingRunRow[];
  coverage_note: string;
};

export type SuperAdminRoutingLabRow = {
  id: string;
  name: string;
  considered: number;
  eligible: number;
  rejected_samples: number;
  selected: number;
  lab_accepted: number;
  lab_rejected: number;
  lab_pending: number;
  branches: Array<{
    id: string;
    name: string;
    code: string;
    considered: number;
    eligible: number;
    rejected_samples: number;
    selected: number;
  }>;
};

export type SuperAdminRoutingLabDetail = SuperAdminRoutingLabRow & {
  runs: SuperAdminRoutingRunRow[];
  count: number;
  page: number;
  page_size: number;
};

export type SuperAdminUnstartedOrder = {
  order_id: string;
  order_number: string;
  order_href: string;
  created_at: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  collection_mode: string | null;
  order_routing_status: string;
  reason: string;
};

export type PagedAssignments<T> = {
  count: number;
  page: number;
  page_size: number;
  results: T[];
};

export type RoutingExceptionsPayload = {
  queues: Record<string, number>;
  queue?: string;
  results: Array<SuperAdminRoutingRunRow | SuperAdminUnstartedOrder>;
  count?: number;
  automatic_reroute: boolean;
};

export async function fetchSuperAdminRoutingOverview(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminRoutingOverview>("superadmin/assignments/overview/", { params });
  return data;
}

export async function fetchSuperAdminRoutingRuns(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedAssignments<SuperAdminRoutingRunRow>>("superadmin/assignments/runs/", { params });
  return data;
}

export async function fetchSuperAdminRoutingRun(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminRoutingRunDetail>(`superadmin/assignments/runs/${id}/`);
  return data;
}

export async function fetchSuperAdminRoutingPincodes(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<PagedAssignments<SuperAdminPincodeRow>>("superadmin/assignments/pincodes/", { params });
  return data;
}

export async function fetchSuperAdminRoutingPincode(code: string, params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminPincodeDetail>(`superadmin/assignments/pincodes/${code}/`, { params });
  return data;
}

export async function fetchSuperAdminRoutingLabs(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<PagedAssignments<SuperAdminRoutingLabRow>>("superadmin/assignments/labs/", { params });
  return data;
}

export async function fetchSuperAdminRoutingLab(id: string, params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminRoutingLabDetail>(`superadmin/assignments/labs/${id}/`, { params });
  return data;
}

export async function fetchSuperAdminRoutingExceptions(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<RoutingExceptionsPayload>("superadmin/assignments/exceptions/", { params });
  return data;
}
