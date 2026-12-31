"use client";

import { SuperAdminRoutingLabPage } from "@/components/superadmin/assignments/SuperAdminRoutingLabPage";
import { useParams } from "next/navigation";

export default function SuperAdminRoutingLabRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminRoutingLabPage labId={params.id} />;
}
