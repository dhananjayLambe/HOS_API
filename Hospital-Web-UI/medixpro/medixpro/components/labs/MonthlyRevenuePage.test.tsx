import { createElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { LabShellHeaderProvider } from "@/lib/labs/layout/lab-shell-header-context";
import { MonthlyRevenuePage } from "@/components/labs/MonthlyRevenuePage";

vi.mock("@/lib/labs/session/lab-session-context", () => ({
  useLabSession: () => ({
    data: {
      operational_access: true,
      lab_user: { is_primary_admin: true },
      branch: { id: "branch-1", branch_name: "Main Branch" },
    },
    status: "success",
    isPending: false,
    isError: false,
    error: null,
    refetch: () => undefined,
    refreshLabSession: async () => undefined,
  }),
}));

vi.mock("@/lib/labs/api/owner-dashboard", () => ({
  fetchOwnerSummary: vi.fn(async () => ({
    month: "2026-12",
    month_rule: "Assigned in the selected month.",
    branch_id: "branch-1",
    branches: [{ id: "branch-1", name: "Main Branch" }],
    lab_payout: "100.00",
    business_value: "150.00",
    platform_fee: "50.00",
    collected_amount: null,
    collected_amount_note: "Patient payment collection data is not currently available.",
    orders_received: 1,
    orders_accepted: 1,
    orders_completed: 1,
    tests_completed: 1,
    orders_rejected: 0,
    orders_cancelled: 0,
    orders_partially_completed: 0,
    tests_booked: 1,
    tests_cancelled: 0,
    tests_rejected: 0,
    top_tests_by_quantity: [{ name: "CBC", booked: 1, completed: 1, cancelled: 0, rejected: 0, lab_payout: "100.00", business_value: "150.00", platform_fee: "50.00" }],
    top_tests_by_payout: [{ name: "CBC", booked: 1, completed: 1, cancelled: 0, rejected: 0, lab_payout: "100.00", business_value: "150.00", platform_fee: "50.00" }],
  })),
  fetchOwnerDetail: vi.fn(async () => ({ rows: [] })),
}));

describe("MonthlyRevenuePage", () => {
  it("renders the monthly business card without crashing", async () => {
    render(createElement(LabShellHeaderProvider, null, createElement(MonthlyRevenuePage)));
    expect(await screen.findByText("Business generated through BiggCare AI")).toBeInTheDocument();
    expect(screen.getByText("Lab payout")).toBeInTheDocument();
  });
});
