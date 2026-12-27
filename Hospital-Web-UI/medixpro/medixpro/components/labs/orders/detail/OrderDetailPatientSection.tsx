"use client";

import { ddClass, ddMuted, dtClass, sectionTitle } from "@/components/labs/orders/detail/detail-styles";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { deleteLabOrderBookingAddress, patchLabOrderBookingAddress } from "@/lib/labs/api/orders";
import type { LabAddressType, LabPatientAddress } from "@/lib/labs/api/orders-types";
import { mapLabOrderListItem } from "@/lib/labs/orders/map-order-row";
import {
  ADDRESS_TYPE_OPTIONS,
  addressTypeLabel,
  collapsedAddressLabel,
  formatAddressPreview,
  localityDefaultsForAdd,
  normalizeAddressType,
} from "@/lib/labs/orders/patient-address";
import type { LabOrderRow } from "@/lib/labs/types";
import { isAxiosError } from "axios";
import { ChevronDown, ChevronUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

type AddressFormState = {
  patientAddressId: string;
  addressType: LabAddressType;
  street: string;
  city: string;
  state: string;
  country: string;
  pincode: string;
};

const EMPTY_FORM: AddressFormState = {
  patientAddressId: "",
  addressType: "home",
  street: "",
  city: "",
  state: "",
  country: "India",
  pincode: "",
};

function formFromAddress(
  address?: {
    patient_address_id?: string;
    id?: string;
    address_type?: string | null;
    address_line_1?: string;
    street?: string;
    city?: string;
    state?: string;
    country?: string;
    pincode?: string;
  } | null,
): AddressFormState {
  if (!address) return { ...EMPTY_FORM };
  return {
    patientAddressId: address.patient_address_id || address.id || "",
    addressType: normalizeAddressType(address.address_type),
    street: address.street || address.address_line_1 || "",
    city: address.city || "",
    state: address.state || "",
    country: address.country || "India",
    pincode: address.pincode || "",
  };
}

function formForAdd(order: LabOrderRow): AddressFormState {
  const locality = localityDefaultsForAdd({
    bookingAddress: order.bookingAddress,
    addressDefaults: order.addressDefaults,
  });
  return {
    ...EMPTY_FORM,
    city: locality.city,
    state: locality.state,
    pincode: locality.pincode,
    country: locality.country,
  };
}

export function OrderDetailPatientSection({
  order,
  onOrderUpdated,
}: {
  order: LabOrderRow;
  onOrderUpdated?: (row: LabOrderRow) => void;
}) {
  const canEdit = order.status === "PENDING";
  const savedAddresses = order.patientAddresses ?? [];
  const booking = order.bookingAddress ?? null;
  const hasAddress = Boolean(
    formatAddressPreview(booking, order.patientAddress).trim() || savedAddresses.length > 0,
  );
  const collapsedLabel = collapsedAddressLabel({
    bookingAddress: booking,
    patientAddress: order.patientAddress,
  });

  const [expanded, setExpanded] = useState(false);
  const [mode, setMode] = useState<"view" | "add" | "edit">(hasAddress ? "view" : "add");
  const [form, setForm] = useState<AddressFormState>(() =>
    hasAddress ? formFromAddress(booking) : formForAdd(order),
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setExpanded(false);
    setMode(hasAddress ? "view" : "add");
    setForm(hasAddress ? formFromAddress(booking) : formForAdd(order));
    setError("");
  }, [order.assignmentId, hasAddress, booking, order.addressDefaults]);

  const selectedSavedId = booking?.patient_address_id ?? "";

  const previewLines = useMemo(() => {
    const source = booking;
    if (!source && !order.patientAddress) return [];
    return [
      { label: "Type", value: addressTypeLabel(source?.address_type) },
      { label: "Street", value: source?.street || source?.address_line_1 || order.patientAddress },
      { label: "City", value: source?.city || "—" },
      { label: "State", value: source?.state || "—" },
      { label: "Pincode", value: source?.pincode || "—" },
    ];
  }, [booking, order.patientAddress]);

  const startAdd = () => {
    setMode("add");
    setForm(formForAdd(order));
    setError("");
  };

  const startEdit = () => {
    setMode("edit");
    setForm(formFromAddress(booking));
    setError("");
  };

  const applySaved = async (address: LabPatientAddress) => {
    if (!canEdit) return;
    setSaving(true);
    setError("");
    try {
      const dto = await patchLabOrderBookingAddress(order.assignmentId, {
        patient_address_id: address.id,
      });
      onOrderUpdated?.(mapLabOrderListItem(dto, order.branch));
      setMode("view");
    } catch (err) {
      setError(readError(err, "Could not select this address."));
    } finally {
      setSaving(false);
    }
  };

  const saveForm = async () => {
    if (!canEdit) return;
    setSaving(true);
    setError("");
    try {
      const dto = await patchLabOrderBookingAddress(order.assignmentId, {
        patient_address_id: mode === "edit" ? form.patientAddressId || undefined : undefined,
        address_type: form.addressType,
        street: form.street,
        city: form.city,
        state: form.state,
        country: form.country,
        pincode: form.pincode,
      });
      onOrderUpdated?.(mapLabOrderListItem(dto, order.branch));
      setMode("view");
    } catch (err) {
      setError(readError(err, "Could not save address."));
    } finally {
      setSaving(false);
    }
  };

  const deleteAddress = async (patientAddressId: string) => {
    if (!canEdit || !patientAddressId) return;
    const confirmed = window.confirm("Delete this address? This cannot be undone.");
    if (!confirmed) return;
    setSaving(true);
    setError("");
    try {
      const dto = await deleteLabOrderBookingAddress(order.assignmentId, patientAddressId);
      onOrderUpdated?.(mapLabOrderListItem(dto, order.branch));
      setMode("view");
    } catch (err) {
      setError(readError(err, "Could not delete address."));
    } finally {
      setSaving(false);
    }
  };

  const currentSavedId = booking?.patient_address_id || "";

  return (
    <section>
      <h3 className={sectionTitle}>Patient</h3>
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm">
        <span className={ddClass}>{order.patient}</span>
        <span className={ddMuted}>
          {order.patientAge || "—"} / {order.patientGender || "—"}
        </span>
        {order.patientPhone ? (
          <span
            className="cursor-not-allowed text-[#374151]"
            title="Calling is not available in this release"
          >
            {order.patientPhone}
          </span>
        ) : (
          <span className={ddMuted}>—</span>
        )}
      </div>
      <dl className="mt-2 text-sm">
        <div>
          <dt className={dtClass}>Address</dt>
          <dd>
            <button
              type="button"
              className="flex w-full items-center justify-between rounded-lg border border-[#ECEBFF] bg-[#F8F7FF] px-3 py-2 text-left text-sm text-[#374151]"
              onClick={() => setExpanded((value) => !value)}
              aria-expanded={expanded}
            >
              <span className={hasAddress ? "text-[#111827]" : "font-medium text-[#5B4BDB]"}>
                {collapsedLabel}
              </span>
              {expanded ? (
                <ChevronUp className="h-4 w-4 shrink-0 text-[#6B7280]" aria-hidden />
              ) : (
                <ChevronDown className="h-4 w-4 shrink-0 text-[#6B7280]" aria-hidden />
              )}
            </button>
          </dd>
        </div>
      </dl>

      {expanded ? (
        <div className="mt-3 space-y-3 rounded-xl border border-[#ECEBFF] p-3">
          {savedAddresses.length > 0 ? (
            <div className="space-y-2">
              <p className={dtClass}>Saved addresses</p>
              {savedAddresses.map((address) => {
                const selected = address.id === selectedSavedId;
                return (
                  <div
                    key={address.id}
                    className={`flex items-start gap-2 rounded-lg border px-3 py-2 ${
                      selected
                        ? "border-[#7C5CFC] bg-[#F4F1FF]"
                        : "border-[#ECEBFF] bg-white"
                    }`}
                  >
                    <button
                      type="button"
                      disabled={!canEdit || saving}
                      onClick={() => applySaved(address)}
                      className="min-w-0 flex-1 text-left text-sm"
                    >
                      <span className="font-medium text-[#111827]">{addressTypeLabel(address.address_type)}</span>
                      <span className="mt-0.5 block text-[#374151]">
                        {formatAddressPreview(address)}
                      </span>
                    </button>
                    {canEdit ? (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        disabled={saving}
                        onClick={(event) => {
                          event.stopPropagation();
                          void deleteAddress(address.id);
                        }}
                      >
                        Delete
                      </Button>
                    ) : null}
                  </div>
                );
              })}
            </div>
          ) : null}

          {mode === "view" && hasAddress ? (
            <div className="space-y-2">
              <dl className="grid grid-cols-1 gap-2 text-sm sm:grid-cols-2">
                {previewLines.map((line) => (
                  <div key={line.label}>
                    <dt className={dtClass}>{line.label}</dt>
                    <dd className={ddMuted}>{line.value || "—"}</dd>
                  </div>
                ))}
              </dl>
              {canEdit ? (
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" size="sm" onClick={startEdit}>
                    Edit address
                  </Button>
                  <Button type="button" variant="secondary" size="sm" onClick={startAdd}>
                    Add another
                  </Button>
                  {currentSavedId ? (
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      disabled={saving}
                      onClick={() => void deleteAddress(currentSavedId)}
                    >
                      Delete
                    </Button>
                  ) : null}
                </div>
              ) : null}
            </div>
          ) : null}

          {canEdit && (mode === "add" || mode === "edit" || !hasAddress) ? (
            <div className="space-y-3">
              <p className={dtClass}>{mode === "edit" ? "Update address" : "Add address"}</p>
              <div className="flex flex-wrap gap-2">
                {ADDRESS_TYPE_OPTIONS.map((option) => {
                  const selected = form.addressType === option.value;
                  return (
                    <Button
                      key={option.value}
                      type="button"
                      size="sm"
                      variant={selected ? "default" : "outline"}
                      onClick={() => setForm((prev) => ({ ...prev, addressType: option.value }))}
                    >
                      {option.label}
                    </Button>
                  );
                })}
              </div>
              <Input
                value={form.street}
                onChange={(event) => setForm((prev) => ({ ...prev, street: event.target.value }))}
                placeholder="Street"
                aria-label="Street"
              />
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <Input
                  value={form.city}
                  onChange={(event) => setForm((prev) => ({ ...prev, city: event.target.value }))}
                  placeholder="City"
                  aria-label="City"
                />
                <Input
                  value={form.state}
                  onChange={(event) => setForm((prev) => ({ ...prev, state: event.target.value }))}
                  placeholder="State"
                  aria-label="State"
                />
                <Input
                  value={form.pincode}
                  onChange={(event) => setForm((prev) => ({ ...prev, pincode: event.target.value }))}
                  placeholder="Pincode"
                  aria-label="Pincode"
                />
                <Input
                  value={form.country}
                  onChange={(event) => setForm((prev) => ({ ...prev, country: event.target.value }))}
                  placeholder="Country"
                  aria-label="Country"
                />
              </div>
              {error ? <p className="text-sm text-red-600">{error}</p> : null}
              <div className="flex flex-wrap gap-2">
                <Button type="button" size="sm" onClick={saveForm} disabled={saving}>
                  {saving ? "Saving…" : "Save address"}
                </Button>
                {hasAddress ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      setMode("view");
                      setError("");
                    }}
                  >
                    Cancel
                  </Button>
                ) : null}
              </div>
            </div>
          ) : null}

          {!canEdit && !hasAddress ? (
            <p className="text-sm text-[#6B7280]">No address saved for this order.</p>
          ) : null}
          {error && mode === "view" ? <p className="text-sm text-red-600">{error}</p> : null}
        </div>
      ) : null}
    </section>
  );
}

function readError(err: unknown, fallback: string): string {
  if (isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
  }
  return fallback;
}
