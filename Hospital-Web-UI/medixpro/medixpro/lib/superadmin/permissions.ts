import type { SuperAdminNavItem } from "./types";

export function hasPortalPermission(
  permissions: string[] | undefined,
  permission: string | null | undefined,
): boolean {
  if (!permission) return true;
  return Boolean(permissions?.includes(permission));
}

export function moduleFromPathname(pathname: string): string | null {
  const normalized = pathname.replace(/\/+$/, "") || "/";
  if (normalized === "/super-admin-dashboard") return "overview";
  const prefix = "/super-admin-dashboard/";
  if (!normalized.startsWith(prefix)) return null;
  const rest = normalized.slice(prefix.length);
  return rest.split("/")[0] || "overview";
}

export function navItemForModule(
  items: SuperAdminNavItem[],
  module: string,
): SuperAdminNavItem | undefined {
  return items.find((item) => item.module === module);
}
