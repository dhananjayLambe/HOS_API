import { createElement } from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { OrderDetailHeader } from "@/components/labs/orders/detail/OrderDetailHeader";
import { Sheet, SheetContent } from "@/components/ui/sheet";
import type { LabOrderRow } from "@/lib/labs/types";

function pendingOrder(overrides: Partial<LabOrderRow> = {}): LabOrderRow {
  return {
    id: "DX2612277CC441D6",
    assignmentId: "asg-1",
    orderUuid: "ord-1",
    patient: "Rachana lambe",
    patientPhone: "9730709922",
    patientAge: 31,
    patientGender: "Female",
    patientAddress: "",
    doctor: "Dhananjay Lambe",
    clinic: "Test Clinic 1",
    tests: [],
    collectionType: "HOME",
    preferredSlot: "—",
    branch: "labmax1 Main Branch",
    status: "PENDING",
    sampleStatus: null,
    reportStatus: null,
    homeCollection: true,
    allowedActions: [],
    createdAt: "now",
    urgency: "ROUTINE",
    timeline: [],
    ...overrides,
  };
}

function renderHeader(order: LabOrderRow) {
  return render(
    createElement(
      Sheet,
      { open: true },
      createElement(SheetContent, null, createElement(OrderDetailHeader, { order })),
    ),
  );
}

describe("OrderDetailHeader", () => {
  it("shows Home collection with the order number", () => {
    renderHeader(pendingOrder());
    expect(screen.getByText("DX2612277CC441D6")).toBeInTheDocument();
    expect(screen.getByText("Home collection")).toBeInTheDocument();
  });

  it("shows Lab visit for a visit order", () => {
    renderHeader(pendingOrder({ collectionType: "VISIT", homeCollection: false }));
    expect(screen.getByText("Lab visit")).toBeInTheDocument();
  });
});
