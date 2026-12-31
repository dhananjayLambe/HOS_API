import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function clinicApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type ClinicListView = "all" | "pending" | "approved" | "rejected" | "inactive" | "active";

export type SuperAdminClinicRow = {
  id: string;
  code: string | null;
  name: string;
  city: string | null;
  pincode: string | null;
  primary_contact: string;
  email: string;
  status: string;
  is_approved: boolean;
  access_status: string;
  registered_at: string | null;
  admin_name: string | null;
  admin_kya_verified: boolean;
  has_admin: boolean;
};

export type SuperAdminClinicCounts = {
  total: number;
  pending: number;
  approved: number;
  rejected: number;
  active: number;
  inactive: number;
};

export type SuperAdminClinicListResponse = {
  count: number;
  page: number;
  page_size: number;
  results: SuperAdminClinicRow[];
  counts: SuperAdminClinicCounts;
};

export type SuperAdminClinicDetail = SuperAdminClinicRow & {
  contact_number_secondary: string;
  website_url: string;
  registration_number: string | null;
  gst_number: string;
  emergency_contact_name: string;
  emergency_contact_number: string;
  emergency_email_address: string;
  kyc_completed: boolean;
  kyc_verified: boolean;
  rejection_reason: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  access_reason: string | null;
  access_changed_by: string | null;
  access_changed_at: string | null;
  address: {
    address: string;
    address2: string;
    city: string;
    state: string;
    pincode: string;
    country: string;
  } | null;
  profile: {
    about: string | null;
    established_year: number | null;
    profile_completion: number;
    status: string;
    kyc_verified: boolean;
  } | null;
  admin: {
    id: string;
    name: string;
    mobile: string;
    email: string;
    kya_completed: boolean;
    kya_verified: boolean;
    approval_date: string | null;
    user_is_active: boolean;
  } | null;
};

export async function fetchSuperAdminClinics(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<SuperAdminClinicListResponse>("superadmin/clinics/", {
    params,
  });
  return data;
}

export async function fetchSuperAdminClinic(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminClinicDetail>(`superadmin/clinics/${id}/`);
  return data;
}

export async function approveClinic(clinicId: string) {
  const { data } = await backendAxiosClient.post(`superadmin/clinics/${clinicId}/approve/`, {});
  return data;
}

export async function rejectClinic(clinicId: string, reason: string) {
  const { data } = await backendAxiosClient.post(`superadmin/clinics/${clinicId}/reject/`, { reason });
  return data;
}

export async function activateClinic(clinicId: string) {
  const { data } = await backendAxiosClient.post(`superadmin/clinics/${clinicId}/activate/`, {});
  return data;
}

export async function deactivateClinic(clinicId: string, reason: string) {
  const { data } = await backendAxiosClient.post(`superadmin/clinics/${clinicId}/deactivate/`, { reason });
  return data;
}
