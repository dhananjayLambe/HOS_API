"use client";

import { SuperAdminRoutingRunPage } from "@/components/superadmin/assignments/SuperAdminRoutingRunPage";
import { useParams } from "next/navigation";

export default function SuperAdminRoutingRunRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminRoutingRunPage runId={params.id} />;
}
