import type {
  LabAddressDefaults,
  LabAddressType,
  LabBookingAddress,
  LabPatientAddress,
} from "@/lib/labs/api/orders-types";

export const ADDRESS_TYPE_OPTIONS: Array<{ value: LabAddressType; label: string }> = [
  { value: "home", label: "Home" },
  { value: "work", label: "Work" },
  { value: "other", label: "Other" },
];

export function normalizeAddressType(value?: string | null): LabAddressType {
  const raw = (value || "home").trim().toLowerCase();
  if (raw === "work" || raw === "other" || raw === "home") return raw;
  return "home";
}

export function addressTypeLabel(value?: string | null): string {
  const type = normalizeAddressType(value);
  return ADDRESS_TYPE_OPTIONS.find((option) => option.value === type)?.label ?? "Home";
}

export function formatAddressPreview(
  address?: LabBookingAddress | LabPatientAddress | null,
  fallback = "",
): string {
  if (!address) return fallback;
  if (address.formatted?.trim()) return address.formatted.trim();
  const line1 =
    ("address_line_1" in address ? address.address_line_1 : undefined) ||
    ("street" in address ? address.street : undefined) ||
    "";
  const parts = [line1, address.city, address.state, address.pincode].filter(
    (part) => typeof part === "string" && part.trim().length > 0,
  );
  return parts.join(", ") || fallback;
}

export function collapsedAddressLabel(options: {
  bookingAddress?: LabBookingAddress | null;
  patientAddress?: string;
}): string {
  const preview = formatAddressPreview(options.bookingAddress, options.patientAddress ?? "");
  if (!preview) return "Add address";
  const type = addressTypeLabel(options.bookingAddress?.address_type);
  return `${type} · ${preview}`;
}

export function localityDefaultsForAdd(options: {
  bookingAddress?: LabBookingAddress | null;
  addressDefaults?: LabAddressDefaults | null;
}): { city: string; state: string; pincode: string; country: string } {
  const booking = options.bookingAddress;
  const bookingCity = booking?.city?.trim() || "";
  const bookingState = booking?.state?.trim() || "";
  const bookingPincode = booking?.pincode?.trim() || "";
  if (bookingCity || bookingState || bookingPincode) {
    return {
      city: bookingCity,
      state: bookingState,
      pincode: bookingPincode,
      country: booking?.country?.trim() || "India",
    };
  }
  const defaults = options.addressDefaults;
  return {
    city: defaults?.city?.trim() || "",
    state: defaults?.state?.trim() || "",
    pincode: defaults?.pincode?.trim() || "",
    country: defaults?.country?.trim() || "India",
  };
}
