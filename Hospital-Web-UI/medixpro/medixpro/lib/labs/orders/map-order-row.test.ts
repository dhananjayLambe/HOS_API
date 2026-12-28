import { describe, expect, it } from "vitest";
import { mapLabOrderListItem } from "@/lib/labs/orders/map-order-row";
import type { LabOrderListItem } from "@/lib/labs/api/orders-types";

const mixedDto: LabOrderListItem = {
  id: "00000000-0000-0000-0000-000000000001",
  order_number: "DX-MIXED",
  patient_name: "Anita Deshmukh",
  patient_phone: "9123456789",
  doctor_name: "Doc Test",
  test_names: ["ANA Profile", "24 Hour Ambulatory Blood Pressure Monitoring"],
  tests: [
    { name: "ANA Profile", is_home_collection_eligible: true },
    { name: "24 Hour Ambulatory Blood Pressure Monitoring", is_home_collection_eligible: false },
  ],
  collection_type: "VISIT",
  preferred_slot_label: "—",
  urgency: "ROUTINE",
  status: "PENDING",
  created_at: "2026-12-27T10:00:00.000Z",
  home_collection: false,
};

describe("mapLabOrderListItem", () => {
  it("uses each test's own home eligibility instead of the order-level flag", () => {
    const row = mapLabOrderListItem(mixedDto);
    expect(row.collectionType).toBe("VISIT");
    expect(row.homeCollection).toBe(false);
    expect(row.tests).toEqual([
      {
        name: "ANA Profile",
        category: "",
        urgency: "ROUTINE",
        homeEligible: true,
        sellingPrice: "",
        tatHours: null,
        tatLabel: "",
      },
      {
        name: "24 Hour Ambulatory Blood Pressure Monitoring",
        category: "",
        urgency: "ROUTINE",
        homeEligible: false,
        sellingPrice: "",
        tatHours: null,
        tatLabel: "",
      },
    ]);
  });

  it("does not stamp every test with the order-level home flag when tests are omitted", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      tests: undefined,
      collection_type: "HOME",
      home_collection: true,
    });
    expect(row.homeCollection).toBe(true);
    expect(row.tests.every((test) => test.homeEligible === false)).toBe(true);
  });

  it("maps patient addresses and booking address from assignment detail", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      patient_addresses: [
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
      booking_address: {
        patient_address_id: "addr-1",
        address_type: "home",
        address_line_1: "Home Street",
        city: "Pune",
        pincode: "411001",
      },
    });
    expect(row.patientAddresses).toHaveLength(1);
    expect(row.bookingAddress?.address_line_1).toBe("Home Street");
  });

  it("maps address defaults from assignment detail", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      address_defaults: {
        city: "kolhapur",
        state: "Maharashtra",
        pincode: "416002",
        country: "India",
        source: "clinic",
      },
    });
    expect(row.addressDefaults?.pincode).toBe("416002");
  });

  it("maps preferred date and slot from the list row", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      preferred_slot_label: "29 Dec 2026 10 AM - 12 PM",
      preferred_date: "2026-12-29",
      preferred_slot: "10 AM - 12 PM",
    });
    expect(row.preferredSlot).toBe("29 Dec 2026 10 AM - 12 PM");
    expect(row.preferredDate).toBe("2026-12-29");
    expect(row.preferredSlotValue).toBe("10 AM - 12 PM");
  });

  it("maps clinic phone from the list row", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      clinic_name: "Test Clinic 1",
      clinic_phone: "9876501234",
    });
    expect(row.clinic).toBe("Test Clinic 1");
    expect(row.clinicPhone).toBe("9876501234");
  });

  it("maps category, selling price, and TAT from each test row", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      tests: [
        {
          name: "ASO Titre",
          is_home_collection_eligible: true,
          category: "Immunology",
          selling_price: "450.00",
          tat_hours: 24,
          tat_label: "24h",
        },
      ],
    });
    expect(row.tests[0]).toMatchObject({
      name: "ASO Titre",
      category: "Immunology",
      sellingPrice: "450.00",
      tatHours: 24,
      tatLabel: "24h",
      homeEligible: true,
    });
  });

  it("maps payment totals and patient confirmation", () => {
    const row = mapLabOrderListItem({
      ...mixedDto,
      payment: {
        lines: [{ name: "ANA Profile", selling_price: "600.00" }],
        collected_amount: "600.00",
        mrp: "690.00",
        discount_amount: "90.00",
      },
      patient_agreed_to_booking: true,
      patient_agreed_amount: "600.00",
    });
    expect(row.payment?.collected_amount).toBe("600.00");
    expect(row.payment?.mrp).toBe("690.00");
    expect(row.patientAgreedToBooking).toBe(true);
    expect(row.patientAgreedAmount).toBe("600.00");
  });
});

