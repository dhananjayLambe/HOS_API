"use client";

import { SuperAdminCollectionLabPage } from "@/components/superadmin/collections/SuperAdminCollectionLabPage";
import { useParams } from "next/navigation";

export default function SuperAdminCollectionLabRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminCollectionLabPage labId={params.id} />;
}
