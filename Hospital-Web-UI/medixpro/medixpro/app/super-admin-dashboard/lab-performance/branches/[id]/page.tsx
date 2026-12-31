"use client";

import { SuperAdminLabPerformanceDetailPage } from "@/components/superadmin/lab-performance/SuperAdminLabPerformanceDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminLabPerformanceBranchRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminLabPerformanceDetailPage branchId={params.id} />;
}
