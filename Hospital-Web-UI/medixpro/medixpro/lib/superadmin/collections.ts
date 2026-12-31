import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function collectionApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type SuperAdminCollectionOverview = {
  home_collections: number;
  lab_visits: number;
  pending_collections: number;
  assigned_collections: number;
  active_collections: number;
  collected: number;
  failed_collections: number;
  cancelled_collections: number;
  scheduled_visits: number;
  confirmed_visits: number;
  checked_in_visits: number;
  completed_visits: number;
  no_show_visits: number;
  cancelled_visits: number;
  sample_tracking_recorded: number;
  sample_receipt_recorded: number;
  sample_rejected: number;
  open_collections_queue: number;
  date_fields: { home_collections: string; lab_visits: string };
  count_sources: Record<string, string>;
  unavailable: string[];
};

export type SuperAdminHomeCollectionRow = {
  id: string;
  order_id: string | null;
  order_number: string | null;
  order_href: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  lab_id: string;
  lab_name: string | null;
  branch_id: string;
  branch_name: string;
  collection_status: string;
  assignment_status: string | null;
  preferred_date: string | null;
  preferred_slot: string;
  confirmed_date: string;
  confirmed_slot: string;
  phlebotomist: string;
  assigned_at: string;
  in_progress_at: string;
  collected_at: string;
  failed_at: string;
  cancelled_at: string;
  failure_reason: string;
  cancellation_reason: string;
  retry_count: number;
  address_snapshot: Record<string, unknown>;
  collection_type: string;
};

export type SuperAdminVisitRow = {
  id: string;
  order_id: string | null;
  order_number: string | null;
  order_href: string | null;
  patient_name: string | null;
  patient_phone: string | null;
  lab_id: string;
  lab_name: string | null;
  branch_id: string;
  branch_name: string;
  status: string;
  assignment_status: string | null;
  appointment_date: string | null;
  appointment_slot: string;
  confirmed_at: string;
  checked_in_at: string;
  completed_at: string;
  no_show_at: string;
  cancelled_at: string;
  no_show_reason: string;
  cancellation_reason: string;
};

export type SuperAdminSampleRow = {
  test_line_id: string;
  test_name: string | null;
  sample_tracking_recorded: boolean;
  sample_barcode: string;
  sample_status: string;
  sample_collected_at: string;
  received_at_lab: string;
  received_by: string;
  rejected_reason: string;
  execution_status: string;
  order_id?: string;
  order_number?: string;
  order_href?: string;
  patient_name?: string | null;
  patient_phone?: string | null;
  collection_or_check_in_label?: string | null;
  collection_or_check_in_at?: string;
};

export type SuperAdminCollectionLabRow = {
  id: string;
  name: string;
  home_collections: number;
  collected: number;
  failed_collections: number;
  lab_visits: number;
  checked_in_visits: number;
  completed_visits: number;
  no_show_visits: number;
  branches: Array<{
    id: string;
    name: string;
    code: string;
    home_collections: number;
    collected: number;
    failed_collections: number;
    lab_visits: number;
    checked_in_visits: number;
    completed_visits: number;
    no_show_visits: number;
  }>;
};

export type SuperAdminHomeCollectionDetail = SuperAdminHomeCollectionRow & {
  samples: SuperAdminSampleRow[];
  collection_collected_at_label: string;
};

export type SuperAdminVisitDetail = SuperAdminVisitRow & {
  samples: SuperAdminSampleRow[];
  visit_checked_in_at_label: string;
};

export type SuperAdminCollectionLabDetail = SuperAdminCollectionLabRow & {
  home: SuperAdminHomeCollectionRow[];
  visits: SuperAdminVisitRow[];
};

export type PagedCollections<T> = {
  count: number;
  page: number;
  page_size: number;
  results: T[];
};

export type CollectionExceptionsPayload = {
  queues: Record<string, number>;
  queue?: string;
  results: Array<SuperAdminHomeCollectionRow | SuperAdminVisitRow | Record<string, unknown>>;
  count?: number;
};

export async function fetchSuperAdminCollectionOverview(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminCollectionOverview>("superadmin/collections/overview/", { params });
  return data;
}

export async function fetchSuperAdminHomeCollections(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedCollections<SuperAdminHomeCollectionRow>>("superadmin/collections/home/", { params });
  return data;
}

export async function fetchSuperAdminHomeCollection(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminHomeCollectionDetail>(`superadmin/collections/home/${id}/`);
  return data;
}

export async function fetchSuperAdminLabVisits(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedCollections<SuperAdminVisitRow>>("superadmin/collections/visits/", { params });
  return data;
}

export async function fetchSuperAdminLabVisit(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminVisitDetail>(`superadmin/collections/visits/${id}/`);
  return data;
}

export async function fetchSuperAdminCollectionSamples(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedCollections<SuperAdminSampleRow>>("superadmin/collections/samples/", { params });
  return data;
}

export async function fetchSuperAdminCollectionLabs(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<PagedCollections<SuperAdminCollectionLabRow>>("superadmin/collections/labs/", { params });
  return data;
}

export async function fetchSuperAdminCollectionLab(id: string, params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminCollectionLabDetail>(`superadmin/collections/labs/${id}/`, { params });
  return data;
}

export async function fetchSuperAdminCollectionExceptions(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<CollectionExceptionsPayload>("superadmin/collections/exceptions/", { params });
  return data;
}
