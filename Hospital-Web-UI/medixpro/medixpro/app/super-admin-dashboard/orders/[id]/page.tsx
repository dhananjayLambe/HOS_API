"use client";

import { SuperAdminOrderDetailPage } from "@/components/superadmin/orders/SuperAdminOrderDetailPage";
import { useParams } from "next/navigation";

export default function SuperAdminOrderDetailRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminOrderDetailPage orderId={params.id} />;
}
