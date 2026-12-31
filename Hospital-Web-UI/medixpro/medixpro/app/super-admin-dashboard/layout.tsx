import { DashboardShellProviders } from "@/components/dashboard-shell-providers";
import { SuperAdminDashboardProviders } from "@/components/superadmin/SuperAdminDashboardProviders";
import { SuperAdminRouteGate } from "@/components/superadmin/SuperAdminRouteGate";
import { SuperAdminShellLayout } from "@/components/superadmin/SuperAdminShellLayout";
import type { ReactNode } from "react";

/** Super Admin UI — standalone route tree (sibling to lab-dashboard and helpdesk). */
export default function SuperAdminDashboardRootLayout({ children }: { children: ReactNode }) {
  return (
    <DashboardShellProviders>
      <SuperAdminDashboardProviders>
        <SuperAdminShellLayout>
          <div className="mx-auto w-full max-w-[1600px]">
            <SuperAdminRouteGate>{children}</SuperAdminRouteGate>
          </div>
        </SuperAdminShellLayout>
      </SuperAdminDashboardProviders>
    </DashboardShellProviders>
  );
}
