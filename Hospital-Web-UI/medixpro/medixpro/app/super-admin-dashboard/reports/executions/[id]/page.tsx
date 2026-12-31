"use client";

import { SuperAdminExecutionPage } from "@/components/superadmin/reports/SuperAdminExecutionPage";
import { useParams } from "next/navigation";

export default function SuperAdminExecutionRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminExecutionPage executionId={params.id} />;
}
