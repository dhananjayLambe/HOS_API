"use client";

/**
 * Super Admin Django Admin handoff.
 * The session cookie must be set on the Django origin, so this calls the API
 * host directly instead of the Next.js /api proxy.
 */

export function isSuperAdminRole(role: string | null | undefined): boolean {
  const normalized = (role || "").trim().toLowerCase();
  return normalized === "superadmin" || normalized === "superuser";
}

export function getDjangoOrigin(): string {
  const candidates = [
    process.env.NEXT_PUBLIC_BACKEND_URL,
    process.env.NEXT_PUBLIC_API_URL,
  ];
  for (const raw of candidates) {
    const value = (raw || "").trim();
    if (value.startsWith("http://") || value.startsWith("https://")) {
      return value.replace(/\/api\/?$/, "").replace(/\/+$/, "");
    }
  }
  return "http://127.0.0.1:8000";
}

export function getDjangoAdminUrl(): string {
  return `${getDjangoOrigin()}/admin/`;
}

export async function openDjangoAdminSession(accessToken: string): Promise<string> {
  const response = await fetch(`${getDjangoOrigin()}/api/auth/admin-session/`, {
    method: "POST",
    credentials: "include",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
  });

  let data: { error?: string; admin_path?: string } = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (!response.ok) {
    throw new Error(data.error || "Super Admin session could not be started.");
  }

  const adminPath = data.admin_path || "/admin/";
  return `${getDjangoOrigin()}${adminPath.startsWith("/") ? adminPath : `/${adminPath}`}`;
}
