import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function patientApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type PatientSource = "doctor" | "clinic" | "self" | "unknown";

export type SuperAdminPatientOverview = {
  total_accounts: number;
  family_profiles: number;
  added_by_doctors: number;
  clinic_staff_added: number;
  self_registered: number;
  unknown_source: number;
  active: number;
  inactive: number;
  top_cities: Array<{ city: string; count: number; share: number }>;
};

export type SuperAdminPatientRow = {
  id: string;
  name: string | null;
  public_id: string | null;
  mobile: string | null;
  city: string | null;
  pincode: string | null;
  source: PatientSource;
  source_label: string;
  creator_name: string | null;
  created_at: string | null;
  is_active: boolean;
  profile_count: number;
};

export type SuperAdminPatientDetail = SuperAdminPatientRow & {
  state: string | null;
  onboarding_source: string;
  profiles: Array<{
    id: string;
    public_id: string | null;
    name: string;
    relation: string;
    is_active: boolean;
  }>;
};

export type SuperAdminPatientListResponse = {
  count: number;
  page: number;
  page_size: number;
  results: SuperAdminPatientRow[];
  counts: SuperAdminPatientOverview;
};

export type GeographyRow = {
  state: string;
  city?: string;
  pincode?: string;
  count: number;
  doctor: number;
  clinic: number;
  self: number;
  unknown: number;
};

export type SuperAdminPatientGeography = {
  total_accounts: number;
  states: GeographyRow[];
  cities: GeographyRow[];
  pincodes: GeographyRow[];
};

export type SuperAdminDoctorAcquisitionRow = {
  id: string;
  name: string;
  specialty: string;
  clinic_affiliation: string;
  city: string | null;
  total_added: number;
  this_month: number;
  last_7_days: number;
  active: number;
  inactive: number;
};

export type SuperAdminDoctorAcquisitionDetail = {
  id: string;
  name: string;
  specialty: string;
  clinic_affiliation: string;
  city: string | null;
  total_added: number;
  count: number;
  page: number;
  page_size: number;
  patients: SuperAdminPatientRow[];
};

export type SuperAdminClinicAcquisitionRow = {
  id: string;
  name: string;
  city: string | null;
  clinic_staff_added: number;
  doctor_mapped: number;
  total_associated: number;
};

export type PagedResponse<T> = {
  count: number;
  page: number;
  page_size: number;
  results: T[];
};

export async function fetchSuperAdminPatientOverview() {
  const { data } = await backendAxiosClient.get<SuperAdminPatientOverview>("superadmin/patients/overview/");
  return data;
}

export async function fetchSuperAdminPatients(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<SuperAdminPatientListResponse>("superadmin/patients/", { params });
  return data;
}

export async function fetchSuperAdminPatient(id: string) {
  const { data } = await backendAxiosClient.get<SuperAdminPatientDetail>(`superadmin/patients/${id}/`);
  return data;
}

export async function fetchSuperAdminPatientGeography(params: Record<string, string | number | undefined> = {}) {
  const { data } = await backendAxiosClient.get<SuperAdminPatientGeography>("superadmin/patients/geography/", { params });
  return data;
}

export async function fetchSuperAdminDoctorAcquisition(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedResponse<SuperAdminDoctorAcquisitionRow>>(
    "superadmin/patients/doctors/",
    { params },
  );
  return data;
}

export async function fetchSuperAdminDoctorAcquisitionDetail(
  id: string,
  params: Record<string, string | number | undefined> = {},
) {
  const { data } = await backendAxiosClient.get<SuperAdminDoctorAcquisitionDetail>(
    `superadmin/patients/doctors/${id}/`,
    { params },
  );
  return data;
}

export async function fetchSuperAdminClinicAcquisition(params: Record<string, string | number | undefined>) {
  const { data } = await backendAxiosClient.get<PagedResponse<SuperAdminClinicAcquisitionRow>>(
    "superadmin/patients/clinics/",
    { params },
  );
  return data;
}
