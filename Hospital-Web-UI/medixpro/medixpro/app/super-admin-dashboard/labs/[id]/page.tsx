"use client";

import { SuperAdminLabDetailPage } from "@/components/superadmin/labs/SuperAdminLabDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminLabDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminLabDetailPage organisationId={params.id} />;
}
