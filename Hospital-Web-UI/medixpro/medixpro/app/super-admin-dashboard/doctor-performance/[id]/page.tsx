"use client";

import { SuperAdminDoctorPerformanceDetailPage } from "@/components/superadmin/doctor-performance/SuperAdminDoctorPerformanceDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminDoctorPerformanceDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminDoctorPerformanceDetailPage doctorId={params.id} />;
}
