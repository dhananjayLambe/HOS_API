"use client";

import { ddMuted, dtClass, sectionTitle } from "@/components/labs/orders/detail/detail-styles";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { deleteLabOrderBookingSlot, patchLabOrderBookingSlot } from "@/lib/labs/api/orders";
import { LAB_PREFERRED_SLOT_OPTIONS } from "@/lib/labs/api/orders-types";
import { mapLabOrderListItem } from "@/lib/labs/orders/map-order-row";
import { isEmptyPreferredSlot, preferredSlotDisplay } from "@/lib/labs/orders/preferred-slot";
import type { LabOrderRow } from "@/lib/labs/types";
import { isAxiosError } from "axios";
import { useEffect, useState } from "react";

function localIsoDate(value: Date): string {
  const year = value.getFullYear();
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function todayIso(): string {
  return localIsoDate(new Date());
}

function tomorrowIso(): string {
  const next = new Date();
  next.setDate(next.getDate() + 1);
  return localIsoDate(next);
}

function readError(err: unknown, fallback: string): string {
  if (isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
  }
  return fallback;
}

export function OrderDetailCollectionSection({
  order,
  onOrderUpdated,
}: {
  order: LabOrderRow;
  onOrderUpdated?: (row: LabOrderRow) => void;
}) {
  const canEdit = order.status === "PENDING" || order.status === "ACCEPTED";
  const hasSlot = !isEmptyPreferredSlot(order.preferredSlot);
  const slotLabel = preferredSlotDisplay(order.status, order.preferredSlot);
  const [editing, setEditing] = useState(!hasSlot && canEdit);
  const [preferredDate, setPreferredDate] = useState(order.preferredDate || todayIso());
  const [preferredSlot, setPreferredSlot] = useState(order.preferredSlotValue || "Flexible");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const slotSaved = !isEmptyPreferredSlot(order.preferredSlot);
    setEditing(!slotSaved && canEdit);
    setPreferredDate(order.preferredDate || todayIso());
    setPreferredSlot(order.preferredSlotValue || "Flexible");
    setError("");
  }, [order.assignmentId, order.preferredDate, order.preferredSlot, order.preferredSlotValue, canEdit]);

  const saveSlot = async () => {
    if (!canEdit) return;
    setSaving(true);
    setError("");
    try {
      const dto = await patchLabOrderBookingSlot(order.assignmentId, {
        preferred_date: preferredDate,
        preferred_slot: preferredSlot,
      });
      onOrderUpdated?.(mapLabOrderListItem(dto, order.branch));
      setEditing(false);
    } catch (err) {
      setError(readError(err, "Could not save preferred slot."));
    } finally {
      setSaving(false);
    }
  };

  const deleteSlot = async () => {
    if (!canEdit || !hasSlot) return;
    const confirmed = window.confirm("Delete this preferred slot?");
    if (!confirmed) return;
    setSaving(true);
    setError("");
    try {
      const dto = await deleteLabOrderBookingSlot(order.assignmentId);
      onOrderUpdated?.(mapLabOrderListItem(dto, order.branch));
      setEditing(true);
    } catch (err) {
      setError(readError(err, "Could not delete preferred slot."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <section>
      <div className="mb-2 flex items-center justify-between gap-2">
        <h3 className={`${sectionTitle} mb-0`}>Collection / visit</h3>
        {canEdit && hasSlot && !editing ? (
          <div className="flex gap-1">
            <Button type="button" variant="ghost" size="sm" onClick={() => setEditing(true)}>
              Edit
            </Button>
            <Button type="button" variant="ghost" size="sm" onClick={deleteSlot} disabled={saving}>
              Delete
            </Button>
          </div>
        ) : null}
      </div>
      <dl className="space-y-2 text-sm">
        <div>
          <dt className={dtClass}>Preferred slot</dt>
          <dd className={ddMuted}>{slotLabel}</dd>
        </div>
      </dl>
      {canEdit && editing ? (
        <div className="mt-3 space-y-3 rounded-xl border border-[#ECEBFF] bg-[#F8F7FF] p-3">
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={preferredDate === todayIso() ? "default" : "outline"}
              onClick={() => setPreferredDate(todayIso())}
            >
              Today
            </Button>
            <Button
              type="button"
              size="sm"
              variant={preferredDate === tomorrowIso() ? "default" : "outline"}
              onClick={() => setPreferredDate(tomorrowIso())}
            >
              Tomorrow
            </Button>
            <Input
              type="date"
              min={todayIso()}
              value={preferredDate}
              onChange={(event) => setPreferredDate(event.target.value)}
              className="h-8 w-[11rem] bg-white"
              aria-label="Preferred date"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {LAB_PREFERRED_SLOT_OPTIONS.map((slot) => (
              <Button
                key={slot}
                type="button"
                size="sm"
                variant={preferredSlot === slot ? "default" : "outline"}
                onClick={() => setPreferredSlot(slot)}
              >
                {slot}
              </Button>
            ))}
          </div>
          {error ? <p className="text-sm text-red-600">{error}</p> : null}
          <div className="flex gap-2">
            <Button type="button" size="sm" onClick={saveSlot} disabled={saving || !preferredDate}>
              {saving ? "Saving..." : hasSlot ? "Update slot" : "Add preferred slot"}
            </Button>
            {hasSlot ? (
              <Button type="button" size="sm" variant="ghost" onClick={() => setEditing(false)} disabled={saving}>
                Cancel
              </Button>
            ) : null}
          </div>
        </div>
      ) : null}
    </section>
  );
}
