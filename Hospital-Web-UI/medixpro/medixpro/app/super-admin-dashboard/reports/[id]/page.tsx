"use client";

import { SuperAdminReportDetailPage } from "@/components/superadmin/reports/SuperAdminReportDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminReportDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminReportDetailPage reportId={params.id} />;
}
