"use client";

import { ddMuted, dtClass, sectionTitle } from "@/components/labs/orders/detail/detail-styles";
import { LabUrgencyBadge } from "@/components/labs/common/LabUrgencyBadge";
import type { LabOrderRow, LabOrderTest } from "@/lib/labs/types";
import { ChevronDown, ChevronUp } from "lucide-react";
import { useState } from "react";

function displayValue(value?: string | null): string {
  const trimmed = (value || "").trim();
  return trimmed || "—";
}

function sellingPriceLabel(test: LabOrderTest): string {
  const raw = (test.sellingPrice || "").trim();
  if (!raw) return "—";
  return raw.startsWith("₹") ? raw : `₹${raw}`;
}

function tatLabel(test: LabOrderTest): string {
  if (test.tatLabel?.trim()) return test.tatLabel.trim();
  if (test.tatHours) return `${test.tatHours}h`;
  return "—";
}

function TestCard({ test }: { test: LabOrderTest }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <li className="rounded-xl border border-[#ECEBFF] bg-[#FAF9FF]/50 text-sm shadow-[0_2px_8px_rgba(124,92,252,0.04)]">
      <button
        type="button"
        className="flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left"
        onClick={() => setExpanded((value) => !value)}
        aria-expanded={expanded}
        aria-label={`${expanded ? "Collapse" : "Expand"} ${test.name}`}
      >
        <span className="font-semibold text-[#111827]">{test.name}</span>
        <span className="flex shrink-0 items-center gap-2">
          <LabUrgencyBadge level={test.urgency} />
          {expanded ? (
            <ChevronUp className="h-4 w-4 text-[#6B7280]" aria-hidden />
          ) : (
            <ChevronDown className="h-4 w-4 text-[#6B7280]" aria-hidden />
          )}
        </span>
      </button>
      {expanded ? (
        <dl className="grid grid-cols-1 gap-1 px-3 pb-2.5 text-xs sm:grid-cols-2">
          <div>
            <dt className={dtClass}>Category</dt>
            <dd className={ddMuted}>{displayValue(test.category)}</dd>
          </div>
          <div>
            <dt className={dtClass}>Selling price</dt>
            <dd className={ddMuted}>{sellingPriceLabel(test)}</dd>
          </div>
          <div>
            <dt className={dtClass}>Home collection</dt>
            <dd className={ddMuted}>{test.homeEligible ? "Eligible" : "Not eligible"}</dd>
          </div>
          <div>
            <dt className={dtClass}>TAT</dt>
            <dd className={ddMuted}>{tatLabel(test)}</dd>
          </div>
        </dl>
      ) : null}
    </li>
  );
}

export function OrderDetailInvestigationsSection({ order }: { order: LabOrderRow }) {
  return (
    <section>
      <h3 className={sectionTitle}>Tests</h3>
      <ul className="space-y-2">
        {order.tests.map((test) => (
          <TestCard key={test.name} test={test} />
        ))}
      </ul>
    </section>
  );
}
