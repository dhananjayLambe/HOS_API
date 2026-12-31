"use client";

import { SuperAdminClinicDetailPage } from "@/components/superadmin/clinics/SuperAdminClinicDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminClinicDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminClinicDetailPage clinicId={params.id} />;
}
