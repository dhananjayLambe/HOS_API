import { describe, expect, it } from "vitest";
import { currentKolkataPeriod, formatInr, monthQuery } from "@/lib/labs/dashboard/monthly-revenue";

describe("monthly revenue helpers", () => {
  it("formats lab payout in INR", () => {
    expect(formatInr("119450")).toContain("1,19,450");
  });

  it("builds the API month from separate year and month", () => {
    expect(monthQuery("2026", "12")).toBe("2026-12");
    expect(currentKolkataPeriod(new Date("2026-12-31T20:00:00Z"))).toEqual({ year: "2027", month: "01" });
  });
});