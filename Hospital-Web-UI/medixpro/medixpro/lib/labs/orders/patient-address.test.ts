import { describe, expect, it } from "vitest";
import {
  collapsedAddressLabel,
  formatAddressPreview,
  localityDefaultsForAdd,
  normalizeAddressType,
} from "@/lib/labs/orders/patient-address";

describe("patient address helpers", () => {
  it("defaults missing type to home", () => {
    expect(normalizeAddressType(undefined)).toBe("home");
    expect(normalizeAddressType("WORK")).toBe("work");
  });

  it("shows Add address when nothing is saved", () => {
    expect(collapsedAddressLabel({ bookingAddress: null, patientAddress: "" })).toBe("Add address");
  });

  it("includes type in the collapsed preview", () => {
    expect(
      collapsedAddressLabel({
        bookingAddress: {
          address_type: "work",
          address_line_1: "Office 9",
          city: "Pune",
          pincode: "411005",
        },
      }),
    ).toBe("Work · Office 9, Pune, 411005");
  });

  it("formats street from either street or address_line_1", () => {
    expect(formatAddressPreview({ street: "Home Street", city: "Pune", pincode: "411001" })).toBe(
      "Home Street, Pune, 411001",
    );
  });

  it("prefers booking locality over clinic defaults when adding another address", () => {
    expect(
      localityDefaultsForAdd({
        bookingAddress: { city: "Pune", state: "MH", pincode: "411001", country: "India" },
        addressDefaults: { city: "kolhapur", state: "Maharashtra", pincode: "416002" },
      }),
    ).toEqual({ city: "Pune", state: "MH", pincode: "411001", country: "India" });
  });

  it("uses clinic defaults when there is no booking address", () => {
    expect(
      localityDefaultsForAdd({
        bookingAddress: null,
        addressDefaults: {
          city: "kolhapur",
          state: "Maharashtra",
          pincode: "416002",
          country: "India",
          source: "clinic",
        },
      }),
    ).toEqual({
      city: "kolhapur",
      state: "Maharashtra",
      pincode: "416002",
      country: "India",
    });
  });
});
