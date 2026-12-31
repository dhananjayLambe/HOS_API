"use client";

import { SuperAdminDoctorDetailPage } from "@/components/superadmin/doctors/SuperAdminDoctorDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminDoctorDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminDoctorDetailPage doctorId={params.id} />;
}
