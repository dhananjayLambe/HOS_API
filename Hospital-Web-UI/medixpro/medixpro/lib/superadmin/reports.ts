import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function reportApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type SuperAdminReportOverview = {
  total_executions: number;
  pending_executions: number;
  in_progress_executions: number;
  completed_executions: number;
  execution_status_counts: Record<string, number>;
  active_reports: number;
  reports_pending_upload: number;
  reports_in_progress: number;
  reports_ready: number;
  reports_delivered: number;
  reports_rejected: number;
  report_status_counts: Record<string, number>;
  report_delivery_pending: number;
  report_delivery_sent: number;
  report_delivery_delivered: number;
  report_delivery_viewed: number;
  report_delivery_failed: number;
  report_delivery_status_counts: Record<string, number>;
  delivery_logs: number;
  delivery_log_status_counts: Record<string, number>;
  open_reports_queue: number;
  date_fields: { executions: string; reports: string; deliveries: string };
  count_sources: Record<string, string>;
  unavailable: string[];
};

export type SuperAdminExecutionRow = {
  id: string;
  order_id: string | null;
  order_number: string | null;
  order_href: string | null;
  test_line_id: string | null;
  test_name: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  lab_id: string | null;
  lab_name: string | null;
  branch_id: string | null;
  branch_name: string | null;
  execution_status: string;
  execution_type: string;
  assignment_status: string | null;
  created_at: string | null;
  updated_at: string | null;
  accepted_at: string;
  started_at: string;
  sample_collected_at: string;
  processing_started_at: string;
  report_ready_at: string;
  completed_at: string;
  failed_at: string;
  cancelled_at: string;
  execution_source: string;
  provisioned_at: string;
  report_id: string | null;
  report_status: string;
  report_delivery_status: string;
  report_href: string | null;
};

export type SuperAdminExecutionDetail = SuperAdminExecutionRow & {
  history: Array<{ label: string; value: string }>;
};

export type SuperAdminReportRow = {
  id: string;
  order_id: string | null;
  order_number: string | null;
  order_href: string | null;
  test_line_id: string | null;
  test_name: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  lab_id: string | null;
  lab_name: string;
  branch_id: string | null;
  branch_name: string;
  report_number: string;
  status: string;
  delivery_status: string;
  revision_number: number;
  supersedes_id: string | null;
  last_reupload_reason: string;
  created_at: string | null;
  updated_at: string | null;
  uploaded_at: string;
  ready_at: string;
  delivered_at: string;
  reviewed_at: string;
  has_usable_primary_artifact: boolean;
  primary_artifact_filename: string;
  primary_artifact_type: string;
  primary_artifact_uploaded_at: string;
  execution_id: string | null;
  execution_status: string;
  execution_href: string | null;
};

export type SuperAdminReportDetail = SuperAdminReportRow & {
  revisions: Array<{
    id: string;
    revision_number: number;
    status: string;
    delivery_status: string;
    supersedes_id: string | null;
    created_at: string | null;
    deleted_at: string | null;
  }>;
  deliveries: SuperAdminDeliveryRow[];
};

export type SuperAdminDeliveryRow = {
  id: string;
  report_id: string | null;
  report_href: string | null;
  order_id: string | null;
  order_number: string | null;
  order_href: string | null;
  test_name: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  lab_id: string | null;
  lab_name: string;
  branch_id: string | null;
  branch_name: string;
  delivery_channel: string;
  delivery_status: string;
  recipient: string;
  sent_at: string;
  delivered_at: string;
  viewed_at: string;
  retry_count: number;
  last_retry_at: string;
  failure_reason: string;
  report_status: string;
  report_delivery_status: string;
  created_at: string | null;
};

export type PagedReports<T> = {
  count: number;
  page: number;
  page_size: number;
  results: T[];
};

export type ReportExceptionsPayload = {
  queues: Record<string, number>;
  queue?: string;
  results: Array<Record<string, unknown>>;
  count?: number;
};

export async function fetchSuperAdminReportOverview(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminReportOverview>("superadmin/reports/overview/", { params });
  return data;
}

export async function fetchSuperAdminExecutions(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedReports<SuperAdminExecutionRow>>("superadmin/reports/executions/", { params });
  return data;
}

export async function fetchSuperAdminExecution(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminExecutionDetail>(`superadmin/reports/executions/${id}/`);
  return data;
}

export async function fetchSuperAdminReports(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedReports<SuperAdminReportRow>>("superadmin/reports/", { params });
  return data;
}

export async function fetchSuperAdminReport(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminReportDetail>(`superadmin/reports/${id}/`);
  return data;
}

export async function fetchSuperAdminReportDeliveries(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedReports<SuperAdminDeliveryRow>>("superadmin/reports/deliveries/", { params });
  return data;
}

export async function fetchSuperAdminReportExceptions(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<ReportExceptionsPayload>("superadmin/reports/exceptions/", { params });
  return data;
}
