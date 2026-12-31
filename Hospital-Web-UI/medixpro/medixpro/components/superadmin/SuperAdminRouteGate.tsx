"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { superAdminNavItemForPath } from "@/components/superadmin/superAdminNavConfig";
import { hasPortalPermission } from "@/lib/superadmin/permissions";
import { useSuperAdminSession } from "@/lib/superadmin/session/super-admin-session-context";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

export function SuperAdminRouteGate({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? "";
  const { data, isPending, isError } = useSuperAdminSession();
  const item = superAdminNavItemForPath(pathname);

  if (isPending && !data) {
    return <div className="text-sm text-[#6B7280]">Loading Super Admin session…</div>;
  }

  if (isError || !data) {
    return (
      <SuperAdminAccessMessage kind="not_authorized" title="Super Admin" />
    );
  }

  if (!item) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Unknown page" />;
  }

  if (!hasPortalPermission(data.permissions, item.permission)) {
    return <SuperAdminAccessMessage kind="not_authorized" title={item.title} />;
  }

  return <>{children}</>;
}
