import { describe, expect, it } from "vitest";
import { getRoleRedirectPath } from "./jwtUtils";
import { getDjangoAdminUrl, isSuperAdminRole } from "./superAdminSession";

describe("staff login redirects", () => {
  it("keeps doctor, helpdesk, and labadmin on their existing dashboards", () => {
    expect(getRoleRedirectPath("doctor")).toBe("/doctor-dashboard");
    expect(getRoleRedirectPath("helpdesk")).toBe("/helpdesk/queue");
    expect(getRoleRedirectPath("labadmin")).toBe("/lab-dashboard");
  });

  it("sends SuperUser and SuperAdmin to the Next.js Super Admin dashboard", () => {
    expect(isSuperAdminRole("superuser")).toBe(true);
    expect(isSuperAdminRole("superadmin")).toBe(true);
    expect(isSuperAdminRole("doctor")).toBe(false);
    expect(getRoleRedirectPath("superuser")).toBe("/super-admin-dashboard/");
    expect(getRoleRedirectPath("superadmin")).toBe("/super-admin-dashboard/");
    expect(getDjangoAdminUrl()).toMatch(/\/admin\/$/);
  });
});
