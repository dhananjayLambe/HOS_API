"use client";

import { ddClass, ddMuted, dtClass, sectionTitle } from "@/components/labs/orders/detail/detail-styles";
import { Checkbox } from "@/components/ui/checkbox";
import { patchLabOrderBookingConfirmation } from "@/lib/labs/api/orders";
import { mapLabOrderListItem } from "@/lib/labs/orders/map-order-row";
import type { LabOrderPayment, LabPaymentLine } from "@/lib/labs/api/orders-types";
import type { LabOrderRow } from "@/lib/labs/types";
import { isAxiosError } from "axios";
import { useState } from "react";

function rupees(value?: string | null): string {
  const raw = (value || "").trim();
  if (!raw) return "₹0.00";
  return raw.startsWith("₹") ? raw : `₹${raw}`;
}

function readError(err: unknown, fallback: string): string {
  if (isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
  }
  return fallback;
}

function lineCollected(line: LabPaymentLine): string {
  return line.collected_amount || line.selling_price;
}

function AmountRows({
  mrp,
  discount,
  collected,
}: {
  mrp?: string | null;
  discount?: string | null;
  collected?: string | null;
}) {
  return (
    <>
      <div className="flex items-center justify-between gap-3">
        <span className={dtClass}>MRP</span>
        <span className={ddMuted}>{rupees(mrp)}</span>
      </div>
      <div className="mt-1 flex items-center justify-between gap-3">
        <span className={dtClass}>Discount amount</span>
        <span className={ddMuted}>{rupees(discount)}</span>
      </div>
      <div className="mt-1 flex items-center justify-between gap-3">
        <span className={dtClass}>Collected amount</span>
        <span className={ddClass}>{rupees(collected)}</span>
      </div>
    </>
  );
}

export function OrderDetailPaymentSection({
  order,
  onOrderUpdated,
}: {
  order: LabOrderRow;
  onOrderUpdated?: (row: LabOrderRow) => void;
}) {
  const payment: LabOrderPayment | null | undefined = order.payment;
  const canConfirm = order.status === "PENDING";
  const agreed = Boolean(order.patientAgreedToBooking);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const saveConfirmation = async (checked: boolean) => {
    if (!canConfirm) return;
    setSaving(true);
    setError("");
    try {
      const dto = await patchLabOrderBookingConfirmation(order.assignmentId, {
        patient_agreed_to_booking: checked,
      });
      onOrderUpdated?.(mapLabOrderListItem(dto, order.branch));
    } catch (err) {
      setError(readError(err, "Could not save patient confirmation."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <section>
      <h3 className={sectionTitle}>Payment details</h3>
      <div className="space-y-3 rounded-xl border border-[#ECEBFF] bg-[#FAF9FF]/50 p-3 text-sm">
        {(payment?.lines ?? []).map((line, index) => (
          <div key={`${line.name}-${index}`} className="space-y-1">
            <p className={ddClass}>{line.name}</p>
            <AmountRows
              mrp={line.mrp}
              discount={line.discount_amount}
              collected={lineCollected(line)}
            />
          </div>
        ))}
        <div className="border-t border-[#ECEBFF] pt-2">
          <p className={`${ddClass} mb-1`}>Order total</p>
          <AmountRows
            mrp={payment?.mrp}
            discount={payment?.discount_amount}
            collected={payment?.collected_amount}
          />
        </div>
        <p className="text-xs text-[#6B7280]">
          Collect only the collected amount from the patient. A different amount is not allowed.
        </p>
        {canConfirm ? (
          <label className="flex items-start gap-2 pt-1 text-sm text-[#374151]">
            <Checkbox
              checked={agreed}
              disabled={saving}
              onCheckedChange={(value) => {
                void saveConfirmation(value === true);
              }}
              aria-label="Patient agreed to pay the collected amount"
            />
            <span>Patient agreed to pay {rupees(payment?.collected_amount)}</span>
          </label>
        ) : agreed ? (
          <p className="text-sm text-[#027A48]">
            Patient agreed to pay {rupees(order.patientAgreedAmount || payment?.collected_amount)}
          </p>
        ) : null}
        {error ? <p className="text-sm text-red-600">{error}</p> : null}
      </div>
    </section>
  );
}
