import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function labApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export async function labBlobApiError(error: unknown): Promise<string> {
  if (axios.isAxiosError(error) && error.response?.data instanceof Blob) {
    try {
      const parsed = JSON.parse(await error.response.data.text()) as { error?: string };
      if (parsed.error) return parsed.error;
    } catch {
      return "Unable to complete the request.";
    }
  }
  return labApiError(error);
}

export function labDocumentPreviewUrl(fileUrl: string | null | undefined): string | null {
  if (!fileUrl) return null;
  if (fileUrl.startsWith("http://") || fileUrl.startsWith("https://") || fileUrl.startsWith("/")) {
    return fileUrl;
  }
  return `/media/${fileUrl.replace(/^\/+/, "")}`;
}

export type LabListView = "all" | "pending" | "approved" | "rejected" | "inactive" | "active";

export type SuperAdminLabOperations = {
  catalogue_total: number;
  priced_active: number;
  unpriced: number;
  unavailable: number;
  expired: number;
  can_receive_new_orders: boolean;
  last_pricing_import_at: string | null;
  last_readiness: { at: string | null; remarks: string | null; state_after: string | null } | null;
  branch_count?: number;
};

export type SuperAdminLabRow = {
  id: string;
  code: string;
  name: string;
  organization_name: string;
  lab_type: string;
  city: string | null;
  pincode: string | null;
  primary_contact: string;
  email: string | null;
  status: string;
  is_verified: boolean;
  onboarding_completed: boolean;
  is_active: boolean;
  is_active_for_orders: boolean;
  registered_at: string | null;
  admin_name: string | null;
  has_admin: boolean;
  document_count: number;
  unverified_documents: number;
};

export type SuperAdminLabCounts = {
  total: number;
  pending: number;
  approved: number;
  rejected: number;
  active: number;
  inactive: number;
};

export type SuperAdminLabListResponse = {
  count: number;
  page: number;
  page_size: number;
  results: SuperAdminLabRow[];
  counts: SuperAdminLabCounts;
};

export type SuperAdminLabDocument = {
  id: string;
  document_type: string;
  document_number: string | null;
  expiry_date: string | null;
  is_verified: boolean;
  verification_notes: string | null;
  verified_by: string | null;
  verified_at: string | null;
  has_file: boolean;
  storage_path: string | null;
  file_url: string | null;
};

export type SuperAdminLabBranchRow = {
  id: string;
  organization_id: string;
  organization_name: string;
  branch_name: string;
  branch_code: string;
  city: string | null;
  pincode: string | null;
  is_active: boolean;
  is_active_for_orders: boolean;
  is_primary_branch: boolean;
  organization_status: string;
};

export type SuperAdminLabDetail = SuperAdminLabRow & {
  owner_name: string;
  owner_designation: string | null;
  registration_number: string | null;
  license_number: string | null;
  pan_number: string | null;
  gst_number: string | null;
  alternate_contact_number: string | null;
  website: string | null;
  home_collection_available: boolean;
  walk_in_collection_available: boolean;
  rejection_reason: string | null;
  approved_by: string | null;
  approved_at: string | null;
  admin: {
    id: string;
    name: string | null;
    mobile: string;
    email: string;
    role: string;
    user_is_active: boolean;
    is_primary_admin: boolean;
  } | null;
  documents: SuperAdminLabDocument[];
  branches: SuperAdminLabBranchRow[];
  operations: SuperAdminLabOperations;
};

export type SuperAdminLabBranchDetail = SuperAdminLabBranchRow & {
  home_collection_available: boolean;
  walk_in_collection_available: boolean;
  emergency_collection_available: boolean;
  accepts_online_orders: boolean;
  opening_time: string | null;
  closing_time: string | null;
  home_collection_radius_km: number;
  report_delivery_hours: number;
  organization_is_active_for_orders: boolean;
  organization_is_verified: boolean;
  organization_onboarding_completed: boolean;
  address: {
    address_line_1: string;
    address_line_2: string | null;
    landmark: string | null;
    city: string;
    state: string;
    pincode: string;
    country: string;
  } | null;
  operations: SuperAdminLabOperations;
};

export type SuperAdminLabPricingRow = {
  service_id: string;
  service_code: string;
  service_name: string;
  category_name: string | null;
  sample_type: string | null;
  lab_department: string | null;
  status: string;
  pricing_id: string | null;
  selling_price: string | null;
  cost_price: string | null;
  report_delivery_hours: number | null;
  home_collection_supported: boolean | null;
  is_available: boolean | null;
  valid_from: string | null;
  valid_to: string | null;
};

export type SuperAdminLabPricingHistoryRow = {
  id: string;
  selling_price: string;
  cost_price: string | null;
  is_active: boolean;
  is_available: boolean;
  report_delivery_hours: number;
  home_collection_supported: boolean;
  valid_from: string | null;
  valid_to: string | null;
  created_by: string | null;
  updated_by: string | null;
  created_at: string | null;
  updated_at: string | null;
  changes: Array<{ field: string; from: unknown; to: unknown }>;
};

export type SuperAdminLabPricingHistoryEvent = {
  id: string;
  actor: string | null;
  at: string | null;
  remarks: string | null;
  changes: Record<string, unknown>;
};

export async function fetchSuperAdminLabs(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<SuperAdminLabListResponse>("superadmin/labs/", { params });
  return data;
}

export async function fetchSuperAdminLab(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminLabDetail>(`superadmin/labs/${id}/`);
  return data;
}

export async function fetchSuperAdminLabBranches(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<{ count: number; results: SuperAdminLabBranchRow[] }>(
    "superadmin/labs/branches/",
    { params },
  );
  return data;
}

export async function fetchSuperAdminLabBranch(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminLabBranchDetail>(`superadmin/labs/branches/${id}/`);
  return data;
}

export async function updateLabBranch(id: string, payload: Record<string, unknown>) {
  const { data } = await backendAxiosClient.patch<SuperAdminLabBranchDetail>(`superadmin/labs/branches/${id}/`, payload);
  return data;
}

export async function approveLab(id: string) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/${id}/approve/`, {});
  return data;
}

export async function rejectLab(id: string, reason: string) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/${id}/reject/`, { reason });
  return data;
}

export async function activateLab(id: string) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/${id}/activate/`, {});
  return data;
}

export async function deactivateLab(id: string, reason: string) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/${id}/deactivate/`, { reason });
  return data;
}

export async function activateLabBranch(id: string) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/branches/${id}/activate/`, {});
  return data;
}

export async function deactivateLabBranch(id: string, reason: string) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/branches/${id}/deactivate/`, { reason });
  return data;
}

export async function reviewLabDocument(orgId: string, documentId: string, status: string, reason = "") {
  const { data } = await backendAxiosClient.post(`superadmin/labs/${orgId}/documents/${documentId}/review/`, {
    status,
    reason,
  });
  return data;
}

export async function fetchLabDocumentBlob(orgId: string, documentId: string, download = false) {
  const { data } = await backendAxiosClient.get<Blob>(`superadmin/labs/${orgId}/documents/${documentId}/`, {
    params: download ? { download: 1 } : undefined,
    responseType: "blob",
  });
  return data;
}

export async function fetchBranchPricing(branchId: string, params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<{
    count: number;
    results: SuperAdminLabPricingRow[];
    missing: SuperAdminLabPricingRow[];
    operations: SuperAdminLabOperations;
  }>(`superadmin/labs/branches/${branchId}/pricing/`, { params });
  return data;
}

export async function updateBranchPricing(branchId: string, payload: Record<string, unknown>) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/branches/${branchId}/pricing/`, payload);
  return data;
}

export async function fetchBranchPricingHistory(branchId: string, serviceId: string) {
  const { data } = await backendAxiosClient.get<{
    results: SuperAdminLabPricingHistoryRow[];
    events: SuperAdminLabPricingHistoryEvent[];
  }>(`superadmin/labs/branches/${branchId}/pricing/${serviceId}/history/`);
  return data;
}

export async function downloadBranchPricingTemplate(branchId: string) {
  const { data } = await backendAxiosClient.get<Blob>(`superadmin/labs/branches/${branchId}/pricing/template/`, {
    responseType: "blob",
  });
  return data;
}

export async function previewBranchPricingImport(branchId: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  const { data } = await backendAxiosClient.post(`superadmin/labs/branches/${branchId}/pricing/preview/`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data as {
    ok: boolean;
    created: number;
    updated: number;
    unchanged: number;
    skipped: number;
    deactivated: number;
    failed: number;
    errors: string[];
    file_hash: string;
  };
}

export async function confirmBranchPricingImport(branchId: string, file: File, fileHash: string) {
  const form = new FormData();
  form.append("file", file);
  form.append("preview_ok", "true");
  form.append("file_hash", fileHash);
  const { data } = await backendAxiosClient.post(`superadmin/labs/branches/${branchId}/pricing/import/`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function checkBranchReadiness(
  branchId: string,
  payload: { pincode: string; tests: string; home_collection: boolean; city?: string },
) {
  const { data } = await backendAxiosClient.post(`superadmin/labs/branches/${branchId}/readiness/`, payload);
  return data as {
    ready: boolean;
    complete: boolean;
    failure_codes: string[];
    checks: Record<string, boolean>;
    sections: Record<string, { passed: boolean; lines: string[]; failure_codes: string[] }>;
    error?: string;
  };
}
