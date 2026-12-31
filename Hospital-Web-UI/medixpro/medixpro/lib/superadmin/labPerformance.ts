import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function labPerformanceApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type LabPerformancePeriod = {
  period: string;
  date_from: string | null;
  date_to: string | null;
  timezone: string;
  label: string;
};

export type LabPerformanceStages = {
  platform_orders: number;
  awaiting_assignment: number;
  no_match: number;
  assigned: number;
  pending_acceptance: number;
  accepted: number;
  rejected: number;
  in_progress: number;
  home_collections: number;
  home_collected: number;
  home_pending: number;
  lab_visits: number;
  visits_checked_in: number;
  visits_completed: number;
  visits_no_show: number;
  test_lines: number;
  test_lines_pending: number;
  test_lines_completed: number;
  test_lines_cancelled: number;
  executions: number;
  executions_pending: number;
  reports_ready: number;
  reports_delivered: number;
  reports_pending: number;
  reports_in_progress: number;
  reports_rejected: number;
  report_delivery_pending: number;
  whatsapp_logs: number;
  whatsapp_sent: number;
  whatsapp_delivered: number;
  whatsapp_viewed: number;
  whatsapp_failed: number;
  orders_completed: number;
  orders_partial: number;
  orders_cancelled: number;
  unassigned_orders: number;
};

export type LabPerformanceFinancials = {
  orders_received: number;
  orders_accepted: number;
  orders_rejected: number;
  orders_cancelled: number;
  orders_completed: number;
  orders_partially_completed: number;
  tests_booked: number;
  tests_completed: number;
  tests_cancelled: number;
  tests_rejected: number;
  billable_items: number;
  billable_orders: number;
  business_value: string;
  lab_payable: string;
  platform_earnings: string;
  doctor_commission: string;
  platform_earnings_per_billable_order: string;
  pending_pricing_items: number;
  split_mismatch_items: number;
  missing_snapshot_items: number;
  collected_amount: null;
  collected_amount_note: string;
  settlement_paid: null;
  settlement_paid_note: string;
};

export type LabPerformanceOverview = {
  period: LabPerformancePeriod;
  stages: LabPerformanceStages;
  kpis: {
    platform_orders: number;
    assigned: number;
    accepted: number;
    rejected: number;
    completed: number;
    reports_ready: number;
    whatsapp_sent: number;
    business_value: string;
    lab_payable: string;
    platform_earnings: string;
    doctor_commission: string;
    missing_snapshot_items: number;
  };
  financials: LabPerformanceFinancials;
  date_fields: Record<string, string>;
  count_sources: Record<string, string>;
  metric_definitions: Record<string, string>;
  collected_amount: null;
  collected_amount_note: string;
  settlement_paid: null;
  settlement_paid_note: string;
  lab?: { id: string; name: string };
  branch?: { id: string; name: string; lab_id: string; lab_name: string };
  branches?: LabPerformanceBranchRow[];
  trends?: LabPerformanceTrendPoint[];
};

export type LabPerformanceTrendPoint = {
  date: string;
  platform_orders: number;
  assigned: number;
  accepted: number;
  rejected: number;
  reports_ready: number;
  whatsapp_logs: number;
  business_value: string;
  platform_earnings: string;
  lab_payable: string;
};

export type LabPerformanceLabRow = {
  id: string;
  name: string;
  assigned: number;
  accepted: number;
  rejected: number;
  completed: number;
  partial: number;
  acceptance_rate: number | null;
  rejection_rate: number | null;
  completion_rate: number | null;
  business_value: string;
  lab_payable: string;
  platform_earnings: string;
  doctor_commission: string;
  missing_snapshot_items: number;
  href: string;
};

export type LabPerformanceBranchRow = LabPerformanceLabRow & {
  lab_id: string;
  lab_name: string;
};

export type LabPerformanceOrderRow = {
  assignment_id: string;
  order_id: string;
  order_number: string;
  lab_name: string;
  branch_name: string;
  assignment_status: string;
  order_status: string;
  routing_status: string;
  source: string;
  collection_mode: string;
  assigned_at: string;
  business_value: string;
  lab_payable: string;
  platform_earnings: string;
  doctor_commission: string;
};

export type LabPerformanceExceptionRow = {
  type: string;
  order_number: string;
  item: string;
  detail: string;
};

export type LabPerformanceFilters = {
  labs: Array<{ id: string; name: string }>;
  branches: Array<{ id: string; name: string; lab_id: string }>;
  periods: string[];
  default_period: string;
  order_statuses: string[];
  assignment_statuses: string[];
  report_statuses: string[];
  delivery_statuses: string[];
  collection_modes: string[];
  order_sources: string[];
  financial_statuses: string[];
};

export type LabPerformanceQuery = {
  period?: string;
  date_from?: string;
  date_to?: string;
  month?: string;
  lab_id?: string;
  branch_id?: string;
  assignment_status?: string;
  order_status?: string;
  order_source?: string;
  collection_mode?: string;
  report_status?: string;
  delivery_status?: string;
  financial_status?: string;
  page?: number;
  page_size?: number;
};

export async function fetchLabPerformanceOverview(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<LabPerformanceOverview>("superadmin/lab-performance/overview/", { params });
  return data;
}

export async function fetchLabPerformanceTrends(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{ period: LabPerformancePeriod; results: LabPerformanceTrendPoint[] }>(
    "superadmin/lab-performance/trends/",
    { params },
  );
  return data;
}

export async function fetchLabPerformanceLabs(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{
    count: number;
    page: number;
    page_size: number;
    results: LabPerformanceLabRow[];
    period: LabPerformancePeriod;
  }>("superadmin/lab-performance/labs/", { params });
  return data;
}

export async function fetchLabPerformanceLab(id: string, params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<LabPerformanceOverview>(`superadmin/lab-performance/labs/${id}/`, { params });
  return data;
}

export async function fetchLabPerformanceBranches(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{
    count: number;
    page: number;
    page_size: number;
    results: LabPerformanceBranchRow[];
    period: LabPerformancePeriod;
  }>("superadmin/lab-performance/branches/", { params });
  return data;
}

export async function fetchLabPerformanceBranch(id: string, params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<LabPerformanceOverview>(`superadmin/lab-performance/branches/${id}/`, { params });
  return data;
}

export async function fetchLabPerformanceOrders(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{
    count: number;
    page: number;
    page_size: number;
    results: LabPerformanceOrderRow[];
    period: LabPerformancePeriod;
  }>("superadmin/lab-performance/orders/", { params });
  return data;
}

export async function fetchLabPerformanceFinancials(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{
    period: LabPerformancePeriod;
    financials: LabPerformanceFinancials;
    labs: LabPerformanceLabRow[];
    branches: LabPerformanceBranchRow[];
    tests: Array<{ name: string; booked: number; billable: number; business_value: string }>;
    packages: Array<{ name: string; booked: number; billable: number; business_value: string }>;
  }>("superadmin/lab-performance/financials/", { params });
  return data;
}

export async function fetchLabPerformanceExceptions(params: LabPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{
    count: number;
    page: number;
    page_size: number;
    results: LabPerformanceExceptionRow[];
    period: LabPerformancePeriod;
  }>("superadmin/lab-performance/exceptions/", { params });
  return data;
}

export async function fetchLabPerformanceFilters() {
  const { data } = await backendAxiosClient.get<LabPerformanceFilters>("superadmin/lab-performance/filters/");
  return data;
}
