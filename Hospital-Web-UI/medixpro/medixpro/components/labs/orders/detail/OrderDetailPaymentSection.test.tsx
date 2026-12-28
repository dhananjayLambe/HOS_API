import { createElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { OrderDetailPaymentSection } from "@/components/labs/orders/detail/OrderDetailPaymentSection";
import { patchLabOrderBookingConfirmation } from "@/lib/labs/api/orders";
import type { LabOrderRow } from "@/lib/labs/types";

vi.mock("@/lib/labs/api/orders", () => ({
  patchLabOrderBookingConfirmation: vi.fn(),
}));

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
    preferredSlot: "28 Dec 2026 Flexible",
    branch: "Pune",
    status: "PENDING",
    sampleStatus: null,
    reportStatus: null,
    homeCollection: false,
    allowedActions: ["reject", "accept"],
    createdAt: "now",
    urgency: "ROUTINE",
    timeline: [],
    payment: {
      lines: [
        {
          name: "Test A",
          selling_price: "600.00",
          collected_amount: "600.00",
          mrp: "690.00",
          discount_amount: "90.00",
        },
        {
          name: "Test B",
          selling_price: "400.00",
          collected_amount: "400.00",
          mrp: "460.00",
          discount_amount: "60.00",
        },
      ],
      collected_amount: "1000.00",
      mrp: "1150.00",
      discount_amount: "150.00",
      currency: "INR",
    },
    patientAgreedToBooking: false,
    ...overrides,
  };
}

describe("OrderDetailPaymentSection", () => {
  it("shows per-test and order totals as MRP, discount, then collected amount", () => {
    render(createElement(OrderDetailPaymentSection, { order: pendingOrder() }));
    expect(screen.getByText("Payment details")).toBeInTheDocument();
    expect(screen.getByText("Test A")).toBeInTheDocument();
    expect(screen.getByText("Test B")).toBeInTheDocument();
    expect(screen.getByText("Order total")).toBeInTheDocument();
    expect(screen.getAllByText("MRP")).toHaveLength(3);
    expect(screen.getAllByText("Discount amount")).toHaveLength(3);
    expect(screen.getAllByText("Collected amount")).toHaveLength(3);
    expect(screen.getByText("₹690.00")).toBeInTheDocument();
    expect(screen.getByText("₹90.00")).toBeInTheDocument();
    expect(screen.getByText("₹600.00")).toBeInTheDocument();
    expect(screen.getByText("₹460.00")).toBeInTheDocument();
    expect(screen.getByText("₹60.00")).toBeInTheDocument();
    expect(screen.getByText("₹400.00")).toBeInTheDocument();
    expect(screen.getByText("₹1150.00")).toBeInTheDocument();
    expect(screen.getByText("₹150.00")).toBeInTheDocument();
    expect(screen.getByText("₹1000.00")).toBeInTheDocument();
  });

  it("shows one test amounts and the same order total", () => {
    render(
      createElement(OrderDetailPaymentSection, {
        order: pendingOrder({
          payment: {
            lines: [
              {
                name: "24 Hour Ambulatory Blood Pressure Monitoring",
                selling_price: "800.00",
                collected_amount: "800.00",
                mrp: "920.00",
                discount_amount: "120.00",
              },
            ],
            collected_amount: "800.00",
            mrp: "920.00",
            discount_amount: "120.00",
          },
        }),
      }),
    );
    expect(screen.getByText("24 Hour Ambulatory Blood Pressure Monitoring")).toBeInTheDocument();
    expect(screen.getAllByText("₹920.00")).toHaveLength(2);
    expect(screen.getAllByText("₹120.00")).toHaveLength(2);
    expect(screen.getAllByText("₹800.00")).toHaveLength(2);
  });

  it("saves patient confirmation of the collected amount", async () => {
    vi.mocked(patchLabOrderBookingConfirmation).mockResolvedValue({
      id: "ord-1",
      order_number: "DX-PAY",
      assignment_id: "asg-1",
      patient_name: "Rachana lambe",
      patient_phone: "9123456789",
      doctor_name: "Dr. Test",
      test_names: [],
      collection_type: "VISIT",
      preferred_slot_label: "28 Dec 2026 Flexible",
      urgency: "ROUTINE",
      status: "PENDING",
      created_at: "2026-12-28T00:00:00.000Z",
      payment: pendingOrder().payment ?? undefined,
      patient_agreed_to_booking: true,
      patient_agreed_amount: "1000.00",
    });
    const onOrderUpdated = vi.fn();
    render(createElement(OrderDetailPaymentSection, { order: pendingOrder(), onOrderUpdated }));
    fireEvent.click(screen.getByLabelText("Patient agreed to pay the collected amount"));
    await waitFor(() => {
      expect(patchLabOrderBookingConfirmation).toHaveBeenCalledWith("asg-1", {
        patient_agreed_to_booking: true,
      });
    });
    expect(onOrderUpdated).toHaveBeenCalled();
  });
});
