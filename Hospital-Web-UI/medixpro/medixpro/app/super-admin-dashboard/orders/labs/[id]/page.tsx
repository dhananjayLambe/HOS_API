"use client";

import { SuperAdminOrderLabPage } from "@/components/superadmin/orders/SuperAdminOrderLabPage";
import { useParams } from "next/navigation";

export default function SuperAdminOrderLabRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminOrderLabPage labId={params.id} />;
}
