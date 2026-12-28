"use client";

import { LabEmptyState } from "@/components/labs/common/LabEmptyState";
import { labBtnSecondary, labCardSurface, labKpiLabel, labKpiValue, labTableCellBody } from "@/components/labs/labDesignTokens";
import { LabOrdersErrorState } from "@/components/labs/orders/LabOrdersErrorState";
import { PricingKpiCapsule } from "@/components/labs/pricing-services/PricingKpiCapsule";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useMonthlyRevenue } from "@/hooks/labs/useMonthlyRevenue";
import type { OwnerDetail, OwnerOrderRow, OwnerTestRow } from "@/lib/labs/api/owner-dashboard";
import { COLLECTED_AMOUNT_NOTE, MONTH_OPTIONS, formatInr } from "@/lib/labs/dashboard/monthly-revenue";
import { useLabShellHeader } from "@/lib/labs/layout/lab-shell-header-context";
import { useLabSession } from "@/lib/labs/session/lab-session-context";
import { cn } from "@/lib/utils";
import {
  Ban,
  CheckCircle2,
  CircleSlash,
  ClipboardList,
  FlaskConical,
  IndianRupee,
  RotateCcw,
  XCircle,
  type LucideIcon,
} from "lucide-react";
import { useMemo, useState } from "react";

const ORDER_METRICS: { key: keyof Pick<OwnerSummaryCounts, "orders_received" | "orders_accepted" | "orders_completed" | "tests_completed" | "orders_rejected" | "orders_cancelled" | "orders_partially_completed">; label: string; icon: LucideIcon }[] = [
  { key: "orders_received", label: "Orders received", icon: ClipboardList },
  { key: "orders_accepted", label: "Orders accepted", icon: CheckCircle2 },
  { key: "orders_completed", label: "Orders completed", icon: CheckCircle2 },
  { key: "tests_completed", label: "Tests completed", icon: FlaskConical },
  { key: "orders_rejected", label: "Orders rejected", icon: XCircle },
  { key: "orders_cancelled", label: "Orders cancelled", icon: Ban },
  { key: "orders_partially_completed", label: "Partially completed", icon: CircleSlash },
];

const TEST_COUNTS: { key: "tests_booked" | "tests_completed" | "tests_cancelled" | "tests_rejected"; label: string; icon: LucideIcon }[] = [
  { key: "tests_booked", label: "Booked tests", icon: FlaskConical },
  { key: "tests_completed", label: "Completed tests", icon: CheckCircle2 },
  { key: "tests_cancelled", label: "Cancelled tests", icon: Ban },
  { key: "tests_rejected", label: "Rejected tests", icon: XCircle },
];

const SELECT_CLASS =
  "mt-1 block h-9 min-w-36 rounded-xl border border-[#ECEBFF] bg-white px-3 text-sm text-[#111827] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#7C5CFC]/30";

type OwnerSummaryCounts = {
  orders_received: number;
  orders_accepted: number;
  orders_completed: number;
  tests_completed: number;
  orders_rejected: number;
  orders_cancelled: number;
  orders_partially_completed: number;
};

function isOrderRow(row: OwnerTestRow | OwnerOrderRow): row is OwnerOrderRow {
  return "order_status" in row;
}

function rowStatus(row: OwnerTestRow | OwnerOrderRow) {
  if (isOrderRow(row)) return row.order_status;
  if (row.rejected) return "Rejected";
  if (row.cancelled) return "Cancelled";
  if (row.completed) return "Completed";
  return "Booked";
}

export function MonthlyRevenuePage() {
  const { data: session } = useLabSession();
  const data = useMonthlyRevenue();
  const [open, setOpen] = useState(false);
  const [group, setGroup] = useState<"test" | "order">("test");
  const [detail, setDetail] = useState<OwnerDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);

  const branchLabel =
    data.branchId === "all"
      ? "All branches"
      : data.summary?.branches.find((branch) => branch.id === data.branchId)?.name || session?.branch?.branch_name || "";

  const headerActions = useMemo(
    () => (
      <Button type="button" variant="outline" size="sm" className="h-8 gap-1.5" onClick={data.refetch} disabled={data.loading}>
        <RotateCcw className={cn("h-3.5 w-3.5", data.loading && "animate-spin")} aria-hidden />
        Refresh
      </Button>
    ),
    [data.loading, data.refetch],
  );

  useLabShellHeader({
    title: "Monthly Revenue",
    description: branchLabel
      ? `${branchLabel} — monthly business generated, lab payout, and platform fee.`
      : "Monthly business generated, lab payout, and platform fee.",
    actions: headerActions,
  });

  const openDetail = async (next: "test" | "order") => {
    setGroup(next);
    setOpen(true);
    setDetailLoading(true);
    setDetailError(null);
    try {
      setDetail(await data.loadDetail(next));
    } catch {
      setDetail(null);
      setDetailError("Could not load revenue details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const years = [String(Number(data.year) - 1), data.year, String(Number(data.year) + 1)];
  const summary = data.summary;

  return (
    <section className="flex flex-col gap-3">
      <div className="sticky top-0 z-20 -mx-1 border-b border-[#ECEBFF] bg-white/95 px-1 py-2.5 backdrop-blur-sm supports-[backdrop-filter]:bg-white/90">
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-xs font-medium text-[#6B7280]">
            Month
            <select value={data.month} onChange={(event) => data.setMonth(event.target.value)} className={SELECT_CLASS}>
              {MONTH_OPTIONS.map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
          <label className="text-xs font-medium text-[#6B7280]">
            Year
            <select value={data.year} onChange={(event) => data.setYear(event.target.value)} className={SELECT_CLASS}>
              {years.map((year) => (
                <option key={year} value={year}>{year}</option>
              ))}
            </select>
          </label>
          <label className="text-xs font-medium text-[#6B7280]">
            Branch
            <select value={data.branchId} onChange={(event) => data.setBranchId(event.target.value)} className={cn(SELECT_CLASS, "min-w-44")}>
              {data.canSelectAllBranches ? <option value="all">All branches</option> : null}
              {(summary?.branches ?? []).map((branch) => (
                <option key={branch.id} value={branch.id}>{branch.name}</option>
              ))}
              {!summary?.branches.length && data.branchId ? <option value={data.branchId}>Current branch</option> : null}
            </select>
          </label>
        </div>
      </div>

      {data.error ? <LabOrdersErrorState message={data.error} onRetry={data.refetch} retrying={data.loading} /> : null}

      {data.loading && !summary ? <RevenueSkeleton /> : null}

      {summary ? (
        <>
          <button
            type="button"
            onClick={() => void openDetail("test")}
            className={cn(labCardSurface, "w-full p-5 text-left")}
          >
            <p className={labKpiLabel}>Business generated through BiggCare AI</p>
            <p className={cn("mt-2", labKpiValue)}>{formatInr(summary.business_value)}</p>
            <p className="mt-2 text-sm text-[#4B5563]">Completed billable diagnostic work · Not cash collected</p>
            <p className="mt-1 text-xs text-[#6B7280]">{summary.collected_amount_note || COLLECTED_AMOUNT_NOTE}</p>
          </button>

          <div className="grid gap-3 md:grid-cols-2">
            <div className={cn(labCardSurface, "p-4")}>
              <p className={labKpiLabel}>Lab payout</p>
              <p className="mt-1 text-2xl font-semibold tabular-nums text-[#111827]">{formatInr(summary.lab_payout)}</p>
              <p className="mt-1 text-xs text-[#6B7280]">Potential lab earnings from the same completed billable work.</p>
            </div>
            <div className={cn(labCardSurface, "p-4")}>
              <p className={labKpiLabel}>Platform fee</p>
              <p className="mt-1 text-2xl font-semibold tabular-nums text-[#111827]">{formatInr(summary.platform_fee)}</p>
              <p className="mt-1 text-xs text-[#6B7280]">Calculated on the same completed billable items.</p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {ORDER_METRICS.map((metric) => (
              <PricingKpiCapsule key={metric.key} label={metric.label} value={summary[metric.key]} icon={metric.icon} />
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            {TEST_COUNTS.map((metric) => (
              <PricingKpiCapsule key={metric.key} label={metric.label} value={summary[metric.key]} icon={metric.icon} />
            ))}
          </div>

          {summary.orders_received === 0 ? (
            <LabEmptyState
              title="No orders in this month"
              description="No orders were received in this month for the selected branch."
            />
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              <RankList title="Top tests by booked quantity" rows={summary.top_tests_by_quantity} valueKey="booked" />
              <RankList title="Top tests by lab payout" rows={summary.top_tests_by_payout} valueKey="lab_payout" />
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <button type="button" className={labBtnSecondary} onClick={() => void openDetail("test")}>Test-wise detail</button>
            <button type="button" className={labBtnSecondary} onClick={() => void openDetail("order")}>Order-wise detail</button>
          </div>
          <p className="text-xs text-[#6B7280]">{summary.month_rule}</p>
        </>
      ) : null}

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[80vh] max-w-5xl overflow-auto">
          <DialogHeader>
            <DialogTitle>{group === "test" ? "Test-wise revenue" : "Order-wise revenue"}</DialogTitle>
            <DialogDescription>
              Rejected and cancelled work stays visible and contributes zero. {COLLECTED_AMOUNT_NOTE}
            </DialogDescription>
          </DialogHeader>
          <div className="flex gap-2">
            <Button type="button" variant={group === "test" ? "default" : "outline"} onClick={() => void openDetail("test")}>Tests</Button>
            <Button type="button" variant={group === "order" ? "default" : "outline"} onClick={() => void openDetail("order")}>Orders</Button>
          </div>
          {detailLoading ? <p className="text-sm text-[#6B7280]">Loading detail…</p> : null}
          {detailError ? <p className="text-sm text-red-700">{detailError}</p> : null}
          {detail ? (
            <div className="overflow-x-auto rounded-xl border border-[#ECEBFF]">
              <table className="w-full text-left text-sm">
                <thead className="bg-[#F8F7FF] text-xs uppercase tracking-wide text-[#6B7280]">
                  <tr>
                    <th className="px-3 py-2 font-medium">Order</th>
                    <th className="px-3 py-2 font-medium">Date</th>
                    <th className="px-3 py-2 font-medium">Patient</th>
                    <th className="px-3 py-2 font-medium">{group === "test" ? "Test" : "Tests"}</th>
                    <th className="px-3 py-2 font-medium">Status</th>
                    <th className="px-3 py-2 font-medium">Business value</th>
                    <th className="px-3 py-2 font-medium">Lab payout</th>
                    <th className="px-3 py-2 font-medium">Platform fee</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.rows.map((row) => (
                    <tr key={`${row.assignment_id}-${"name" in row ? row.name : row.order_number}`} className="border-t border-[#F0EEFF]">
                      <td className={cn("px-3 py-2", labTableCellBody)}>{row.order_number}</td>
                      <td className={cn("px-3 py-2", labTableCellBody)}>{row.order_date}</td>
                      <td className={cn("px-3 py-2", labTableCellBody)}>{row.patient_name || "—"}</td>
                      <td className={cn("px-3 py-2", labTableCellBody)}>{isOrderRow(row) ? row.tests.join(", ") : row.name}</td>
                      <td className={cn("px-3 py-2", labTableCellBody)}>{rowStatus(row)}</td>
                      <td className={cn("px-3 py-2 tabular-nums", labTableCellBody)}>{formatInr(row.selling_price)}</td>
                      <td className={cn("px-3 py-2 tabular-nums", labTableCellBody)}>{formatInr(row.lab_payout)}</td>
                      <td className={cn("px-3 py-2 tabular-nums", labTableCellBody)}>{formatInr(row.platform_fee)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </DialogContent>
      </Dialog>
    </section>
  );
}

function RevenueSkeleton() {
  return (
    <div className="flex flex-col gap-3" aria-hidden>
      <div className="h-36 animate-pulse rounded-2xl border border-[#ECEBFF] bg-[#F4F1FF]" />
      <div className="grid gap-3 md:grid-cols-2">
        <div className="h-24 animate-pulse rounded-2xl border border-[#ECEBFF] bg-[#F4F1FF]" />
        <div className="h-24 animate-pulse rounded-2xl border border-[#ECEBFF] bg-[#F4F1FF]" />
      </div>
      <div className="flex flex-wrap gap-2">
        {Array.from({ length: 6 }).map((_, index) => (
          <div key={index} className="h-9 w-36 animate-pulse rounded-full border border-[#ECEBFF] bg-[#F4F1FF]" />
        ))}
      </div>
    </div>
  );
}

function RankList({ title, rows, valueKey }: { title: string; rows: { name: string; booked: number; lab_payout: string }[]; valueKey: "booked" | "lab_payout" }) {
  return (
    <SectionCard title={title} compact>
      {rows.length === 0 ? (
        <p className="px-3 py-4 text-sm text-[#6B7280]">No tests in this month.</p>
      ) : (
        <ul className="divide-y divide-[#F0EEFF] px-3 py-1">
          {rows.slice(0, 5).map((row) => (
            <li key={row.name} className="flex items-center justify-between gap-3 py-2 text-sm">
              <span className="flex min-w-0 items-center gap-2 text-[#111827]">
                <IndianRupee className="h-3.5 w-3.5 shrink-0 text-[#7C5CFC]" aria-hidden />
                <span className="truncate">{row.name}</span>
              </span>
              <span className="tabular-nums font-semibold text-[#111827]">
                {valueKey === "booked" ? row.booked : formatInr(row.lab_payout)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </SectionCard>
  );
}
