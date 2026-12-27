import { createElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { OrderDetailCollectionSection } from "@/components/labs/orders/detail/OrderDetailCollectionSection";
import { deleteLabOrderBookingSlot, patchLabOrderBookingSlot } from "@/lib/labs/api/orders";
import type { LabOrderRow } from "@/lib/labs/types";

vi.mock("@/lib/labs/api/orders", () => ({
  patchLabOrderBookingSlot: vi.fn(),
  deleteLabOrderBookingSlot: vi.fn(),
}));

function pendingOrder(overrides: Partial<LabOrderRow> = {}): LabOrderRow {
  return {
    id: "DX-COL",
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
    preferredDate: null,
    preferredSlotValue: null,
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

describe("OrderDetailCollectionSection", () => {
  it("keeps preferred slot and hides type and branch", () => {
    render(
      createElement(OrderDetailCollectionSection, {
        order: pendingOrder({ preferredSlot: "Today 4-6 PM", preferredDate: "2026-12-28", preferredSlotValue: "Flexible" }),
      }),
    );
    expect(screen.getByText("Preferred slot")).toBeInTheDocument();
    expect(screen.getByText("Today 4-6 PM")).toBeInTheDocument();
    expect(screen.queryByText("Type")).not.toBeInTheDocument();
    expect(screen.queryByText("Branch")).not.toBeInTheDocument();
    expect(screen.queryByText("labmax1 Main Branch")).not.toBeInTheDocument();
    expect(screen.queryByText("Home collection")).not.toBeInTheDocument();
  });

  it("lets pending orders add a preferred slot", async () => {
    vi.mocked(patchLabOrderBookingSlot).mockResolvedValue({
      id: "ord-1",
      order_number: "DX-COL",
      assignment_id: "asg-1",
      patient_name: "Rachana lambe",
      patient_phone: "9730709922",
      doctor_name: "Dhananjay Lambe",
      test_names: [],
      collection_type: "HOME",
      preferred_slot_label: "29 Dec 2026 10 AM - 12 PM",
      preferred_date: "2026-12-29",
      preferred_slot: "10 AM - 12 PM",
      urgency: "ROUTINE",
      status: "PENDING",
      created_at: "2026-12-28T00:00:00.000Z",
    });
    const onOrderUpdated = vi.fn();
    render(createElement(OrderDetailCollectionSection, { order: pendingOrder(), onOrderUpdated }));
    expect(screen.queryByText("—")).not.toBeInTheDocument();
    expect(screen.queryByText("-")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add preferred slot" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Tomorrow" }));
    fireEvent.click(screen.getByRole("button", { name: "10 AM - 12 PM" }));
    fireEvent.click(screen.getByRole("button", { name: "Add preferred slot" }));
    await waitFor(() => {
      expect(patchLabOrderBookingSlot).toHaveBeenCalledWith(
        "asg-1",
        expect.objectContaining({ preferred_slot: "10 AM - 12 PM" }),
      );
    });
    expect(onOrderUpdated).toHaveBeenCalled();
  });

  it("lets accepted orders edit the preferred slot", () => {
    render(
      createElement(OrderDetailCollectionSection, {
        order: pendingOrder({
          status: "ACCEPTED",
          preferredSlot: "28 Dec 2026 Flexible",
          preferredDate: "2026-12-28",
          preferredSlotValue: "Flexible",
        }),
      }),
    );
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete" })).toBeInTheDocument();
  });

  it("updates a saved slot with PATCH", async () => {
    vi.mocked(patchLabOrderBookingSlot).mockResolvedValue({
      id: "ord-1",
      order_number: "DX-COL",
      assignment_id: "asg-1",
      patient_name: "Rachana lambe",
      patient_phone: "9730709922",
      doctor_name: "Dhananjay Lambe",
      test_names: [],
      collection_type: "HOME",
      preferred_slot_label: "29 Dec 2026 4 PM - 6 PM",
      preferred_date: "2026-12-29",
      preferred_slot: "4 PM - 6 PM",
      urgency: "ROUTINE",
      status: "PENDING",
      created_at: "2026-12-28T00:00:00.000Z",
    });
    const onOrderUpdated = vi.fn();
    render(
      createElement(OrderDetailCollectionSection, {
        order: pendingOrder({
          preferredSlot: "28 Dec 2026 10 AM - 12 PM",
          preferredDate: "2026-12-28",
          preferredSlotValue: "10 AM - 12 PM",
        }),
        onOrderUpdated,
      }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    fireEvent.click(screen.getByRole("button", { name: "4 PM - 6 PM" }));
    fireEvent.click(screen.getByRole("button", { name: "Update slot" }));
    await waitFor(() => {
      expect(patchLabOrderBookingSlot).toHaveBeenCalledWith(
        "asg-1",
        expect.objectContaining({ preferred_slot: "4 PM - 6 PM" }),
      );
    });
    expect(onOrderUpdated).toHaveBeenCalled();
  });

  it("deletes a saved preferred slot", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(deleteLabOrderBookingSlot).mockResolvedValue({
      id: "ord-1",
      order_number: "DX-COL",
      assignment_id: "asg-1",
      patient_name: "Rachana lambe",
      patient_phone: "9730709922",
      doctor_name: "Dhananjay Lambe",
      test_names: [],
      collection_type: "HOME",
      preferred_slot_label: "—",
      preferred_date: null,
      preferred_slot: null,
      urgency: "ROUTINE",
      status: "PENDING",
      created_at: "2026-12-28T00:00:00.000Z",
    });
    const onOrderUpdated = vi.fn();
    render(
      createElement(OrderDetailCollectionSection, {
        order: pendingOrder({
          preferredSlot: "28 Dec 2026 10 AM - 12 PM",
          preferredDate: "2026-12-28",
          preferredSlotValue: "10 AM - 12 PM",
        }),
        onOrderUpdated,
      }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    await waitFor(() => {
      expect(deleteLabOrderBookingSlot).toHaveBeenCalledWith("asg-1");
    });
    expect(onOrderUpdated).toHaveBeenCalled();
  });

  it("hides slot editing after reject", () => {
    render(
      createElement(OrderDetailCollectionSection, {
        order: pendingOrder({ status: "REJECTED", preferredSlot: "—" }),
      }),
    );
    expect(screen.getByText("-")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Add preferred slot" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Edit" })).not.toBeInTheDocument();
  });
});
