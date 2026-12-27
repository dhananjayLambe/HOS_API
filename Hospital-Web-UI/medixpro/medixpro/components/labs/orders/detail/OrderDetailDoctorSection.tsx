"use client";

import { ddClass, ddMuted, dtClass, sectionTitle } from "@/components/labs/orders/detail/detail-styles";
import { Button } from "@/components/ui/button";
import type { LabOrderRow } from "@/lib/labs/types";
import { ExternalLink } from "lucide-react";

function telHref(phone: string): string {
  const digits = phone.replace(/[^\d+]/g, "");
  return digits ? `tel:${digits}` : "";
}

export function OrderDetailDoctorSection({ order }: { order: LabOrderRow }) {
  const clinicPhone = (order.clinicPhone || "").trim();
  const callHref = telHref(clinicPhone);

  return (
    <section>
      <h3 className={sectionTitle}>Doctor</h3>
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm">
        <span className={ddClass}>{order.doctor || "—"}</span>
        <span className={ddMuted}>{order.clinic || "—"}</span>
        {clinicPhone && callHref ? (
          <a
            href={callHref}
            className="font-medium text-[#5B4BDB] underline-offset-2 hover:underline"
            title="Call clinic"
          >
            {clinicPhone}
          </a>
        ) : (
          <span className={ddMuted}>—</span>
        )}
      </div>
      {order.prescriptionUrl ? (
        <dl className="mt-2 text-sm">
          <div>
            <dt className={dtClass}>Prescription</dt>
            <dd>
              <Button variant="link" className="h-auto p-0 text-[#7C5CFC]" asChild>
                <a href={order.prescriptionUrl} target="_blank" rel="noopener noreferrer">
                  Open link <ExternalLink className="ml-1 inline h-3 w-3" />
                </a>
              </Button>
            </dd>
          </div>
        </dl>
      ) : null}
    </section>
  );
}
