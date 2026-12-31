"use client";

import { SuperAdminVisitPage } from "@/components/superadmin/collections/SuperAdminVisitPage";
import { useParams } from "next/navigation";

export default function SuperAdminVisitRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminVisitPage visitId={params.id} />;
}
