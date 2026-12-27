import { describe, expect, it } from "vitest";
import { preferredSlotDisplay } from "@/lib/labs/orders/preferred-slot";

describe("preferredSlotDisplay", () => {
  it("shows a hyphen only for rejected orders with no slot", () => {
    expect(preferredSlotDisplay("REJECTED", "—")).toBe("-");
    expect(preferredSlotDisplay("PENDING", "—")).toBe("");
    expect(preferredSlotDisplay("ACCEPTED", "")).toBe("");
  });

  it("keeps a saved slot label", () => {
    expect(preferredSlotDisplay("PENDING", "29 Dec 2026 10 AM - 12 PM")).toBe(
      "29 Dec 2026 10 AM - 12 PM",
    );
  });
});
