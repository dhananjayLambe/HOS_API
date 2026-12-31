import { describe, expect, it } from "vitest";
import { hasPortalPermission, moduleFromPathname } from "./permissions";

describe("super admin portal permissions", () => {
  it("requires the declared portal permission", () => {
    expect(hasPortalPermission(["doctor.view", "overview.view"], "doctor.view")).toBe(true);
    expect(hasPortalPermission(["overview.view"], "doctor.view")).toBe(false);
  });

  it("maps dashboard paths to module slugs", () => {
    expect(moduleFromPathname("/super-admin-dashboard/")).toBe("overview");
    expect(moduleFromPathname("/super-admin-dashboard/doctors/")).toBe("doctors");
    expect(moduleFromPathname("/super-admin-dashboard/clinics/")).toBe("clinics");
    expect(moduleFromPathname("/super-admin-dashboard/clinics/abc/")).toBe("clinics");
    expect(moduleFromPathname("/super-admin-dashboard/labs/")).toBe("labs");
    expect(moduleFromPathname("/super-admin-dashboard/labs/abc/")).toBe("labs");
    expect(moduleFromPathname("/super-admin-dashboard/labs/branches/abc/")).toBe("labs");
    expect(moduleFromPathname("/super-admin-dashboard/report-delivery/")).toBe("report-delivery");
  });
});
