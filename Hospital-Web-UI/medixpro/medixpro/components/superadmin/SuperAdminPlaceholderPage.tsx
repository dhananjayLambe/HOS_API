"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { fetchSuperAdminModule } from "@/lib/superadmin/api";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";

export function SuperAdminPlaceholderPage({ module, title }: { module: string; title: string }) {
  const query = useQuery({
    queryKey: ["super-admin-module", module],
    queryFn: () => fetchSuperAdminModule(module),
    retry: false,
  });

  if (query.isPending) {
    return <div className="text-sm text-[#6B7280]">Checking module access…</div>;
  }

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title={title} />;
  }

  return <SuperAdminAccessMessage kind="not_implemented" title={title} />;
}
