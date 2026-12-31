import { backendAxiosClient } from "@/lib/axiosClient";
import axios from "axios";

export function doctorPerformanceApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { error?: string; message?: string } | undefined;
    return data?.error || data?.message || error.message;
  }
  if (error instanceof Error) return error.message;
  return "Action failed.";
}

export type DoctorPerformancePeriod = {
  period: string;
  date_from: string | null;
  date_to: string | null;
  timezone: string;
  label: string;
};

export type DoctorPerformanceOverview = {
  period: DoctorPerformancePeriod;
  kpis: {
    completed_consultations: number;
    tests_prescribed: number;
    orders_generated: number;
    medicines_prescribed: number;
    tests_completed: number;
    ordered_selling_value: string;
    completed_selling_value: string;
    doctor_earning: string;
    lab_payout: string;
    platform_earning: string;
  };
  consultations: {
    completed: number;
    cancelled: number;
    no_show: number;
    unattributed: number;
    visit_types: { walk_in: number; follow_up: number; scheduled: number };
  };
  diagnostics: {
    tests_prescribed: number;
    catalog_advised: number;
    packages_advised: number;
    custom_advised: number;
    orders_generated: number;
    test_lines: number;
    tests_completed: number;
    conversion_numerator: number;
    conversion_denominator: number;
    conversion: number | null;
    unlinked_eligible: number;
    ordered_selling_value: string;
    completed_selling_value: string;
    doctor_earning: string;
    lab_payout: string;
    platform_earning: string;
    completed_doctor_earning: string;
    completed_lab_payout: string;
    completed_platform_earning: string;
  };
  medicines: {
    prescriptions: number;
    medicine_items: number;
    consultations_with_medicines: number;
  };
  adoption: {
    doctors_with_activity: number;
    login_frequency: string;
    active_days?: number;
    last_activity?: string;
  };
  count_sources: Record<string, string>;
  date_fields: Record<string, string>;
  metric_definitions: Record<string, string>;
  unavailable: string[];
  filters: { doctor_id: string | null; clinic_id: string | null; specialty: string | null };
  doctor?: {
    id: string;
    name: string;
    specialty: string;
    application_status: string;
  };
  trends?: DoctorPerformanceTrendPoint[];
};

export type DoctorPerformanceTrendPoint = {
  date: string;
  completed_consultations: number;
  tests_prescribed: number;
  orders_generated: number;
  medicines_prescribed: number;
  tests_completed: number;
  ordered_selling_value: string;
};

export type DoctorPerformanceDoctorRow = {
  id: string;
  name: string;
  specialty: string;
  consultations: number;
  tests_advised: number;
  tests_completed: number;
  orders_generated: number;
  medicines: number;
  ordered_selling_value: string;
  completed_selling_value: string;
  doctor_earning: string;
  lab_payout: string;
  platform_earning: string;
  conversion_numerator: number;
  conversion_denominator: number;
  conversion: number | null;
  active_days: number;
  last_activity: string;
  login_frequency: string;
  href: string;
};

export type DoctorPerformanceFilters = {
  doctors: Array<{ id: string; name: string; specialty: string }>;
  clinics: Array<{ id: string; name: string }>;
  specialties: string[];
  periods: string[];
  default_period: string;
};

export type DoctorPerformanceQuery = {
  period?: string;
  date_from?: string;
  date_to?: string;
  doctor_id?: string;
  clinic_id?: string;
  specialty?: string;
  page?: number;
  page_size?: number;
};

export async function fetchDoctorPerformanceOverview(params: DoctorPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<DoctorPerformanceOverview>("superadmin/doctor-performance/overview/", { params });
  return data;
}

export async function fetchDoctorPerformanceTrends(params: DoctorPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{ period: DoctorPerformancePeriod; results: DoctorPerformanceTrendPoint[] }>(
    "superadmin/doctor-performance/trends/",
    { params },
  );
  return data;
}

export async function fetchDoctorPerformanceDoctors(params: DoctorPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<{
    count: number;
    page: number;
    page_size: number;
    results: DoctorPerformanceDoctorRow[];
    period: DoctorPerformancePeriod;
  }>("superadmin/doctor-performance/doctors/", { params });
  return data;
}

export async function fetchDoctorPerformanceDoctor(id: string, params: DoctorPerformanceQuery = {}) {
  const { data } = await backendAxiosClient.get<DoctorPerformanceOverview>(`superadmin/doctor-performance/doctors/${id}/`, { params });
  return data;
}

export async function fetchDoctorPerformanceFilters() {
  const { data } = await backendAxiosClient.get<DoctorPerformanceFilters>("superadmin/doctor-performance/filters/");
  return data;
}
