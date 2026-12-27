import { createElement } from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { OrderDetailDoctorSection } from "@/components/labs/orders/detail/OrderDetailDoctorSection";
import type { LabOrderRow } from "@/lib/labs/types";

function pendingOrder(overrides: Partial<LabOrderRow> = {}): LabOrderRow {
  return {
    id: "DX-DOC",
    assignmentId: "asg-1",
    orderUuid: "ord-1",
    patient: "Rachana lambe",
    patientPhone: "9123456789",
    patientAge: 34,
    patientGender: "Female",
    patientAddress: "",
    doctor: "Dhananjay Lambe",
    clinic: "Test Clinic 1",
    clinicPhone: "9876501234",
    tests: [],
    collectionType: "HOME",
    preferredSlot: "—",
    branch: "Pune",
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

describe("OrderDetailDoctorSection", () => {
  it("shows doctor, clinic, and a callable clinic number", () => {
    render(createElement(OrderDetailDoctorSection, { order: pendingOrder() }));
    expect(screen.getByText("Dhananjay Lambe")).toBeInTheDocument();
    expect(screen.getByText("Test Clinic 1")).toBeInTheDocument();
    const phone = screen.getByRole("link", { name: "9876501234" });
    expect(phone).toHaveAttribute("href", "tel:9876501234");
  });

  it("shows a dash when the clinic number is missing", () => {
    render(createElement(OrderDetailDoctorSection, { order: pendingOrder({ clinicPhone: "" }) }));
    expect(screen.getByText("—")).toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });
});
