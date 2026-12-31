import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function doctorApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type DoctorListView =
  | "all"
  | "onboarding"
  | "kyc"
  | "pending"
  | "approved"
  | "rejected"
  | "suspended";

export type SuperAdminDoctorRow = {
  id: string;
  application_reference: string;
  name: string;
  mobile: string;
  email: string;
  specialty: string;
  city: string | null;
  pincode: string | null;
  application_status: string;
  kyc_overall_status: string;
  account_access_status: string;
  documents_complete: boolean;
  duplicate_warning: boolean;
  pan_card_number: string;
  aadhar_card_number: string;
  medical_registration_number: string | null;
  submitted_at: string | null;
  sla_overdue: boolean;
  assigned_reviewer: string | null;
  uploaded_documents: UploadedDocument[];
};

export type UploadedDocument = {
  id: string;
  source: "version" | "legacy";
  kind: string;
  label: string;
  status: string;
  uploaded: boolean;
  original_name: string;
  document_id: string | null;
  education_id: string | null;
  membership_id: string | null;
  is_current: boolean;
  can_review: boolean;
  version: number | null;
};

export type DocumentChecklistItem = {
  kind: string;
  label: string;
  uploaded: boolean;
  education_id: string | null;
  membership_id: string | null;
  files: UploadedDocument[];
};

export type SuperAdminDoctorCounts = {
  total: number;
  onboarding: number;
  kyc: number;
  pending: number;
  approved: number;
  rejected: number;
  suspended: number;
  by_city: Record<string, number>;
  by_pincode: Record<string, number>;
  by_specialty: Record<string, number>;
  pending_by_city: Record<string, number>;
  outcomes_by_specialty: Record<string, { approved: number; rejected: number }>;
};

export type SuperAdminDoctorListResponse = {
  count: number;
  page: number;
  page_size: number;
  results: SuperAdminDoctorRow[];
  counts: SuperAdminDoctorCounts;
};

export type SuperAdminDoctorDetail = SuperAdminDoctorRow & {
  dob: string | null;
  gender: string | null;
  address: string | null;
  state: string | null;
  medical_council: string | null;
  registration_valid_upto: string | null;
  pan_card_number_full: string | null;
  aadhar_card_number_full: string | null;
  education: Array<{
    id: string;
    qualification: string;
    institute: string;
    year_of_completion: number;
    has_certificate: boolean;
  }>;
  documents: {
    pan: DocumentRef | null;
    aadhaar: DocumentRef | null;
    registration: DocumentRef | null;
    education: DocumentRef[];
  };
  legacy_documents: Array<{
    kind: string;
    label: string;
    original_name: string;
    education_id?: string;
  }>;
  document_checklist: DocumentChecklistItem[];
  document_versions: Array<DocumentRef & { is_current: boolean }>;
  duplicate_details: unknown[];
  correction_note: string | null;
  rejection_reason: string | null;
  notes: Array<{ id: string; note: string; author: string | null; created_at: string }>;
  timeline: Array<{
    id: string;
    action: string;
    details: Record<string, unknown>;
    actor: string | null;
    created_at: string;
  }>;
  completeness: {
    documents_complete: boolean;
    has_address: boolean;
    has_specialty: boolean;
    education_count: number;
  };
};

export type DocumentRef = {
  id: string;
  kind: string;
  version: number;
  status: string;
  uploaded_at: string | null;
  original_name: string;
  education_id: string | null;
  rejection_reason: string | null;
};

export async function fetchSuperAdminDoctors(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<SuperAdminDoctorListResponse>("superadmin/doctors/", {
    params,
  });
  return data;
}

export async function fetchSuperAdminDoctor(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminDoctorDetail>(`superadmin/doctors/${id}/`);
  return data;
}

export async function fetchLegacyDoctorDocumentBlob(
  doctorId: string,
  kind: string,
  download = false,
  educationId?: string,
) {
  const { data } = await backendAxiosClient.get<Blob>(`superadmin/doctors/${doctorId}/legacy-documents/${kind}/`, {
    params: {
      ...(download ? { download: 1 } : {}),
      ...(educationId ? { education_id: educationId } : {}),
    },
    responseType: "blob",
  });
  return data;
}

export async function fetchMembershipDoctorDocumentBlob(doctorId: string, membershipId: string, download = false) {
  const { data } = await backendAxiosClient.get<Blob>(
    `superadmin/doctors/${doctorId}/membership-documents/${membershipId}/`,
    {
      params: download ? { download: 1 } : undefined,
      responseType: "blob",
    },
  );
  return data;
}

export async function fetchDoctorDocumentBlob(doctorId: string, documentId: string, download = false) {
  const { data } = await backendAxiosClient.get<Blob>(
    `superadmin/doctors/${doctorId}/documents/${documentId}/`,
    {
      params: download ? { download: 1 } : undefined,
      responseType: "blob",
    },
  );
  return data;
}

export async function reviewDoctorDocument(
  doctorId: string,
  documentId: string,
  status: string,
  reason = "",
) {
  const { data } = await backendAxiosClient.post(
    `superadmin/doctors/${doctorId}/documents/${documentId}/review/`,
    { status, reason },
  );
  return data;
}

export async function addDoctorReviewNote(doctorId: string, note: string) {
  const { data } = await backendAxiosClient.post(`superadmin/doctors/${doctorId}/notes/`, { note });
  return data;
}

export async function assignDoctorReviewer(doctorId: string) {
  const { data } = await backendAxiosClient.post(`superadmin/doctors/${doctorId}/assign/`, {});
  return data;
}

export async function requestDoctorCorrection(doctorId: string, note: string) {
  const { data } = await backendAxiosClient.post(`superadmin/doctors/${doctorId}/correction/`, { note });
  return data;
}

export async function approveDoctor(doctorId: string) {
  const { data } = await backendAxiosClient.post(`superadmin/doctors/${doctorId}/approve/`, {});
  return data;
}

export async function rejectDoctor(doctorId: string, reason: string) {
  const { data } = await backendAxiosClient.post(`superadmin/doctors/${doctorId}/reject/`, { reason });
  return data;
}

export async function deleteDoctorApplication(doctorId: string) {
  const { data } = await backendAxiosClient.delete(`superadmin/doctors/${doctorId}/`);
  return data;
}

export async function deactivateDoctor(doctorId: string) {
  const { data } = await backendAxiosClient.post(`superadmin/doctors/${doctorId}/deactivate/`, {});
  return data;
}
