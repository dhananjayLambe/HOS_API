"use client";

import { SuperAdminHomeCollectionPage } from "@/components/superadmin/collections/SuperAdminHomeCollectionPage";
import { useParams } from "next/navigation";

export default function SuperAdminHomeCollectionRoute() {
  const params = useParams<{ id: string }>();
  return <SuperAdminHomeCollectionPage collectionId={params.id} />;
}
