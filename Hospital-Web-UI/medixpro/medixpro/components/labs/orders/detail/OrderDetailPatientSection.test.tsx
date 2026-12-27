import { createElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { OrderDetailPatientSection } from "@/components/labs/orders/detail/OrderDetailPatientSection";
import type { LabOrderRow } from "@/lib/labs/types";

vi.mock("@/lib/labs/api/orders", () => ({
  patchLabOrderBookingAddress: vi.fn(),
  deleteLabOrderBookingAddress: vi.fn(),
}));

function pendingOrder(overrides: Partial<LabOrderRow> = {}): LabOrderRow {
  return {
    id: "DX-ADDR",
    assignmentId: "asg-1",
    orderUuid: "ord-1",
    patient: "Rachana lambe",
    patientPhone: "9123456789",
    patientAge: 34,
    patientGender: "Female",
    patientAddress: "",
    patientAddresses: [],
    bookingAddress: null,
    doctor: "Dr. Test",
    clinic: "Clinic",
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

describe("OrderDetailPatientSection", () => {
  it("keeps name, age/gender, and phone visible and shows Add address when none exists", () => {
    render(createElement(OrderDetailPatientSection, { order: pendingOrder() }));
    expect(screen.getByText("Rachana lambe")).toBeInTheDocument();
    expect(screen.getByText("34 / Female")).toBeInTheDocument();
    expect(screen.getByText("9123456789")).toBeInTheDocument();
    expect(screen.getByText("Add address")).toBeInTheDocument();
  });

  it("shows a typed preview when a booking address exists", () => {
    render(
      createElement(OrderDetailPatientSection, {
        order: pendingOrder({
          collectionType: "VISIT",
          homeCollection: false,
          patientAddress: "Office 9, Pune, 411005",
          bookingAddress: {
            address_type: "work",
            address_line_1: "Office 9",
            city: "Pune",
            pincode: "411005",
            formatted: "Office 9, Pune, 411005",
          },
        }),
      }),
    );
    expect(screen.getByText("Work · Office 9, Pune, 411005")).toBeInTheDocument();
  });

  it("expands to Home/Work/Other buttons defaulting to Home", () => {
    render(createElement(OrderDetailPatientSection, { order: pendingOrder() }));
    fireEvent.click(screen.getByRole("button", { name: /Add address/i }));
    expect(screen.getByRole("button", { name: "Home" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Work" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Other" })).toBeInTheDocument();
    expect(screen.getByLabelText("Street")).toBeInTheDocument();
  });

  it("prefills city state and pincode on Add address and leaves street empty", () => {
    render(
      createElement(OrderDetailPatientSection, {
        order: pendingOrder({
          addressDefaults: {
            city: "kolhapur",
            state: "Maharashtra",
            pincode: "416002",
            country: "India",
            source: "clinic",
          },
        }),
      }),
    );
    fireEvent.click(screen.getByRole("button", { name: /Add address/i }));
    expect(screen.getByLabelText("Street")).toHaveValue("");
    expect(screen.getByLabelText("City")).toHaveValue("kolhapur");
    expect(screen.getByLabelText("State")).toHaveValue("Maharashtra");
    expect(screen.getByLabelText("Pincode")).toHaveValue("416002");
    fireEvent.change(screen.getByLabelText("City"), { target: { value: "Pune" } });
    expect(screen.getByLabelText("City")).toHaveValue("Pune");
  });

  it("shows Delete for a pending saved address", () => {
    render(
      createElement(OrderDetailPatientSection, {
        order: pendingOrder({
          patientAddress: "Home Street, Pune, 411001",
          patientAddresses: [
            {
              id: "addr-1",
              address_type: "home",
              street: "Home Street",
              city: "Pune",
              state: "MH",
              country: "India",
              pincode: "411001",
            },
          ],
          bookingAddress: {
            patient_address_id: "addr-1",
            address_type: "home",
            address_line_1: "Home Street",
            city: "Pune",
            pincode: "411001",
            formatted: "Home Street, Pune, 411001",
          },
        }),
      }),
    );
    fireEvent.click(screen.getByRole("button", { name: /Home · Home Street/i }));
    expect(screen.getAllByRole("button", { name: "Delete" }).length).toBeGreaterThan(0);
  });
});
