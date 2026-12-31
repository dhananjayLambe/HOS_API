"use client";

import { AUTH_LOGOUT_EVENT } from "@/lib/authLogout";
import { useAuth } from "@/lib/authContext";
import { isSuperAdminRole } from "@/lib/superAdminSession";
import { fetchSuperAdminNavigation, fetchSuperAdminSession } from "@/lib/superadmin/api";
import type { SuperAdminNavigation, SuperAdminSession } from "@/lib/superadmin/types";
import { QueryClient, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import { createContext, useContext, useEffect, useMemo, useRef, type ReactNode } from "react";

export const SUPER_ADMIN_SESSION_QUERY_KEY = ["super-admin-session"] as const;
export const SUPER_ADMIN_NAV_QUERY_KEY = ["super-admin-navigation"] as const;

export function clearSuperAdminSessionCache(queryClient: QueryClient): void {
  void queryClient.removeQueries({ queryKey: SUPER_ADMIN_SESSION_QUERY_KEY });
  void queryClient.removeQueries({ queryKey: SUPER_ADMIN_NAV_QUERY_KEY });
}

export type SuperAdminSessionContextValue = {
  data: SuperAdminSession | undefined;
  navigation: SuperAdminNavigation | undefined;
  isPending: boolean;
  isError: boolean;
  error: Error | null;
};

const SuperAdminSessionContext = createContext<SuperAdminSessionContextValue | null>(null);

function isPermissionDenied(error: unknown): boolean {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

export function SuperAdminDashboardProviders({ children }: { children: ReactNode }) {
  const { sessionChecked, isAuthenticated, role, user, logout } = useAuth();
  const queryClient = useQueryClient();
  const enabled = sessionChecked && isAuthenticated && isSuperAdminRole(role);
  const userId = user?.user_id ?? null;
  const prevUserId = useRef<string | null>(null);

  useEffect(() => {
    const onAuthLogout = () => clearSuperAdminSessionCache(queryClient);
    window.addEventListener(AUTH_LOGOUT_EVENT, onAuthLogout);
    return () => window.removeEventListener(AUTH_LOGOUT_EVENT, onAuthLogout);
  }, [queryClient]);

  useEffect(() => {
    if (prevUserId.current !== null && prevUserId.current !== userId) {
      clearSuperAdminSessionCache(queryClient);
    }
    prevUserId.current = userId;
  }, [userId, queryClient]);

  const sessionQuery = useQuery({
    queryKey: SUPER_ADMIN_SESSION_QUERY_KEY,
    queryFn: fetchSuperAdminSession,
    enabled,
    staleTime: 10 * 60 * 1000,
    retry: 1,
    refetchOnWindowFocus: false,
  });

  const navigationQuery = useQuery({
    queryKey: SUPER_ADMIN_NAV_QUERY_KEY,
    queryFn: fetchSuperAdminNavigation,
    enabled: enabled && sessionQuery.isSuccess,
    staleTime: 10 * 60 * 1000,
    retry: 1,
    refetchOnWindowFocus: false,
  });

  useEffect(() => {
    if (isPermissionDenied(sessionQuery.error) || isPermissionDenied(navigationQuery.error)) {
      void logout();
    }
  }, [sessionQuery.error, navigationQuery.error, logout]);

  const value = useMemo<SuperAdminSessionContextValue>(
    () => ({
      data: sessionQuery.data,
      navigation: navigationQuery.data,
      isPending: sessionQuery.isPending || navigationQuery.isPending,
      isError: sessionQuery.isError || navigationQuery.isError,
      error:
        sessionQuery.error instanceof Error
          ? sessionQuery.error
          : navigationQuery.error instanceof Error
            ? navigationQuery.error
            : null,
    }),
    [
      sessionQuery.data,
      sessionQuery.isPending,
      sessionQuery.isError,
      sessionQuery.error,
      navigationQuery.data,
      navigationQuery.isPending,
      navigationQuery.isError,
      navigationQuery.error,
    ],
  );

  return <SuperAdminSessionContext.Provider value={value}>{children}</SuperAdminSessionContext.Provider>;
}

export function useSuperAdminSession(): SuperAdminSessionContextValue {
  const ctx = useContext(SuperAdminSessionContext);
  if (!ctx) {
    throw new Error("useSuperAdminSession must be used within SuperAdminDashboardProviders");
  }
  return ctx;
}
