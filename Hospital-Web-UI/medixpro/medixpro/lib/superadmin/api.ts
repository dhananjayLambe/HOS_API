import { backendAxiosClient } from "@/lib/axiosClient";
import type {
  SuperAdminModuleAccess,
  SuperAdminNavigation,
  SuperAdminOverview,
  SuperAdminSession,
} from "./types";

export async function fetchSuperAdminSession(): Promise<SuperAdminSession> {
  const { data } = await backendAxiosClient.get<SuperAdminSession>("superadmin/me/");
  return data;
}

export async function fetchSuperAdminNavigation(): Promise<SuperAdminNavigation> {
  const { data } = await backendAxiosClient.get<SuperAdminNavigation>("superadmin/navigation/");
  return data;
}

export async function fetchSuperAdminOverview(): Promise<SuperAdminOverview> {
  const { data } = await backendAxiosClient.get<SuperAdminOverview>("superadmin/overview/");
  return data;
}

export async function fetchSuperAdminModule(module: string): Promise<SuperAdminModuleAccess> {
  const { data } = await backendAxiosClient.get<SuperAdminModuleAccess>(`superadmin/modules/${module}/`);
  return data;
}
