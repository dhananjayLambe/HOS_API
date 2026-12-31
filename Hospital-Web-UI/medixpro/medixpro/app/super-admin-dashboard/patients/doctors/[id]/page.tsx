"use client";

import { SuperAdminDoctorAcquisitionPage } from "@/components/superadmin/patients/SuperAdminDoctorAcquisitionPage";
import { useParams } from "next/navigation";

export default function SuperAdminDoctorAcquisitionRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminDoctorAcquisitionPage doctorId={params.id} />;
}
