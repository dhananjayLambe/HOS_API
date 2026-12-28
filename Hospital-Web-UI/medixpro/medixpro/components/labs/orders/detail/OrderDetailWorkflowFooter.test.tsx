import { createElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { OrderDetailWorkflowFooter } from "@/components/labs/orders/detail/OrderDetailWorkflowFooter";
import type { LabOrderRow } from "@/lib/labs/types";

function pendingOrder(overrides: Partial<LabOrderRow> = {}): LabOrderRow {
  return {
    id: "DX-PAY",
    assignmentId: "asg-1",
    orderUuid: "ord-1",
    patient: "Rachana lambe",
    patientPhone: "9123456789",
    patientAge: 34,
    patientGender: "Female",
    patientAddress: "",
    doctor: "Dr. Test",
    clinic: "Clinic",
    tests: [],
    collectionType: "VISIT",
    preferredSlot: "—",
    branch: "Pune",
    status: "PENDING",
    sampleStatus: null,
    reportStatus: null,
    homeCollection: false,
    allowedActions: ["reject", "accept"],
    createdAt: "now",
    urgency: "ROUTINE",
    timeline: [],
    patientAgreedToBooking: false,
    ...overrides,
  };
}

describe("OrderDetailWorkflowFooter", () => {
  it("disables Accept until the patient confirms the collected amount", () => {
    render(
      createElement(OrderDetailWorkflowFooter, {
        order: pendingOrder(),
        actionLoading: null,
        isActionEnabled: (key) => key === "reject" || false,
        onAction: vi.fn(),
        rejectDialogOpen: false,
        onRejectDialogOpenChange: vi.fn(),
        rejectReason: "",
        onRejectReasonChange: vi.fn(),
        onConfirmReject: vi.fn(),
      }),
    );
    expect(screen.getByRole("button", { name: "Accept order" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Reject" })).toBeEnabled();
  });

  it("enables Accept after patient confirmation", () => {
    render(
      createElement(OrderDetailWorkflowFooter, {
        order: pendingOrder({ patientAgreedToBooking: true }),
        actionLoading: null,
        isActionEnabled: () => true,
        onAction: vi.fn(),
        rejectDialogOpen: false,
        onRejectDialogOpenChange: vi.fn(),
        rejectReason: "",
        onRejectReasonChange: vi.fn(),
        onConfirmReject: vi.fn(),
      }),
    );
    expect(screen.getByRole("button", { name: "Accept order" })).toBeEnabled();
  });
});
