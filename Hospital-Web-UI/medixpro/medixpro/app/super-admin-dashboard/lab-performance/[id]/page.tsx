"use client";

import { SuperAdminLabPerformanceDetailPage } from "@/components/superadmin/lab-performance/SuperAdminLabPerformanceDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminLabPerformanceLabRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminLabPerformanceDetailPage labId={params.id} />;
}
