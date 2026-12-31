"use client";

import { SuperAdminRoutingPincodePage } from "@/components/superadmin/assignments/SuperAdminRoutingPincodePage";
import { useParams } from "next/navigation";

export default function SuperAdminRoutingPincodeRoute() {
  const params = useParams<{ code: string }>();
  return <SuperAdminRoutingPincodePage code={params.code} />;
}
