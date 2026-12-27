import { createElement } from "react";
import { describe, expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { OrderDetailInvestigationsSection } from "@/components/labs/orders/detail/OrderDetailInvestigationsSection";
import type { LabOrderRow } from "@/lib/labs/types";

function pendingOrder(overrides: Partial<LabOrderRow> = {}): LabOrderRow {
  return {
    id: "DX-TEST",
    assignmentId: "asg-1",
    orderUuid: "ord-1",
    patient: "Rachana lambe",
    patientPhone: "9123456789",
    patientAge: 34,
    patientGender: "Female",
    patientAddress: "",
    doctor: "Dhananjay Lambe",
    clinic: "Test Clinic 1",
    tests: [
      {
        name: "ASO Titre",
        category: "Immunology",
        urgency: "ROUTINE",
        homeEligible: true,
        sellingPrice: "450.00",
        tatHours: 24,
        tatLabel: "24h",
      },
    ],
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

describe("OrderDetailInvestigationsSection", () => {
  it("keeps test details collapsed until that test is expanded", () => {
    render(createElement(OrderDetailInvestigationsSection, { order: pendingOrder() }));
    expect(screen.getByText("Tests")).toBeInTheDocument();
    expect(screen.getByText("ASO Titre")).toBeInTheDocument();
    expect(screen.queryByText("Immunology")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Expand ASO Titre/i }));
    expect(screen.getByText("Immunology")).toBeInTheDocument();
    expect(screen.getByText("₹450.00")).toBeInTheDocument();
    expect(screen.getByText("Eligible")).toBeInTheDocument();
    expect(screen.getByText("24h")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Collapse ASO Titre/i }));
    expect(screen.queryByText("Immunology")).not.toBeInTheDocument();
  });
});
