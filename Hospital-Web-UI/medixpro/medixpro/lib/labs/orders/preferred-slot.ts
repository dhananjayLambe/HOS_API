const EMPTY_SLOT_LABELS = new Set(["", "—", "-"]);

export function isEmptyPreferredSlot(value?: string | null): boolean {
  return EMPTY_SLOT_LABELS.has((value || "").trim());
}

/** Rejected orders show `-` when no slot exists. Other statuses keep a blank until a slot is saved. */
export function preferredSlotDisplay(status: string, preferredSlot?: string | null): string {
  if (!isEmptyPreferredSlot(preferredSlot)) return (preferredSlot || "").trim();
  return status === "REJECTED" ? "-" : "";
}
