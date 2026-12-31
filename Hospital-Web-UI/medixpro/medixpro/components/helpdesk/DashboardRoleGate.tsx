"use client";

import { useAuth } from "@/lib/authContext";
import { getRoleRedirectPath, isLabAdminRole } from "@/lib/jwtUtils";
import { isSuperAdminRole } from "@/lib/superAdminSession";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo } from "react";

export function isLabDashboardPath(pathname: string) {
  return pathname === "/lab-dashboard" || pathname.startsWith("/lab-dashboard/");
}

export function isSuperAdminDashboardPath(pathname: string) {
  return pathname === "/super-admin-dashboard" || pathname.startsWith("/super-admin-dashboard/");
}

/**
 * Blocks unauthenticated users from every `(dashboard)` / lab / Super Admin shell route.
 * Also keeps helpdesk users on the helpdesk queue, labadmin on `/lab-dashboard/*`,
 * and Super Admin on `/super-admin-dashboard/*`.
 */
export function DashboardRoleGate({ children }: { children: React.ReactNode }) {
  const { role, sessionChecked, isAuthenticated } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  const allowHelpdeskHere = useMemo(() => {
    return pathname === "/profile" || pathname.startsWith("/profile/");
  }, [pathname]);

  const allowLabadminOnDashboard = useMemo(() => isLabDashboardPath(pathname), [pathname]);
  const allowSuperAdminOnDashboard = useMemo(() => isSuperAdminDashboardPath(pathname), [pathname]);

  const onLabPath = useMemo(() => isLabDashboardPath(pathname), [pathname]);
  const onSuperAdminPath = useMemo(() => isSuperAdminDashboardPath(pathname), [pathname]);

  useEffect(() => {
    if (!sessionChecked) return;
    if (!isAuthenticated) {
      router.replace("/auth/login");
    }
  }, [sessionChecked, isAuthenticated, router]);

  useEffect(() => {
    if (!sessionChecked || !isAuthenticated) return;
    if (role?.toLowerCase() === "helpdesk" && !allowHelpdeskHere) {
      router.replace("/helpdesk/queue");
    }
  }, [role, sessionChecked, isAuthenticated, router, allowHelpdeskHere]);

  useEffect(() => {
    if (!sessionChecked || !isAuthenticated) return;
    if (isLabAdminRole(role) && !allowLabadminOnDashboard) {
      router.replace("/lab-dashboard/");
    }
  }, [role, sessionChecked, isAuthenticated, router, allowLabadminOnDashboard]);

  useEffect(() => {
    if (!sessionChecked || !isAuthenticated) return;
    if (isSuperAdminRole(role) && !allowSuperAdminOnDashboard) {
      router.replace("/super-admin-dashboard/");
    }
  }, [role, sessionChecked, isAuthenticated, router, allowSuperAdminOnDashboard]);

  useEffect(() => {
    if (!sessionChecked || !isAuthenticated || !role) return;
    if (onLabPath && !isLabAdminRole(role)) {
      const redirectPath = getRoleRedirectPath(role);
      if (redirectPath.startsWith("http://") || redirectPath.startsWith("https://")) {
        window.location.href = redirectPath;
        return;
      }
      router.replace(redirectPath);
    }
  }, [role, sessionChecked, isAuthenticated, router, onLabPath]);

  useEffect(() => {
    if (!sessionChecked || !isAuthenticated || !role) return;
    if (onSuperAdminPath && !isSuperAdminRole(role)) {
      const redirectPath = getRoleRedirectPath(role);
      router.replace(redirectPath);
    }
  }, [role, sessionChecked, isAuthenticated, router, onSuperAdminPath]);

  if (!sessionChecked) {
    return (
      <div className="flex min-h-[40vh] items-center justify-center text-sm text-muted-foreground">Loading…</div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  if (role?.toLowerCase() === "helpdesk" && !allowHelpdeskHere) {
    return null;
  }

  if (isLabAdminRole(role) && !allowLabadminOnDashboard) {
    return null;
  }

  if (isSuperAdminRole(role) && !allowSuperAdminOnDashboard) {
    return null;
  }

  if (onLabPath && role && !isLabAdminRole(role)) {
    return null;
  }

  if (onSuperAdminPath && role && !isSuperAdminRole(role)) {
    return null;
  }

  return <>{children}</>;
}
