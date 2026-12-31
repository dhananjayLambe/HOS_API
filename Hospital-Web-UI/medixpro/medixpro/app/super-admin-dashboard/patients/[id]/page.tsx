"use client";

import { SuperAdminPatientDetailPage } from "@/components/superadmin/patients/SuperAdminPatientDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminPatientDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminPatientDetailPage accountId={params.id} />;
}
