"use client";

import { SuperAdminLabBranchDetailPage } from "@/components/superadmin/labs/SuperAdminLabBranchDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminLabBranchDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminLabBranchDetailPage branchId={params.id} />;
}
