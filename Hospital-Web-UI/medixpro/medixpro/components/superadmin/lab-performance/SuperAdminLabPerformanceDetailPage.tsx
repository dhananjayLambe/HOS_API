"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { fetchLabPerformanceBranch, fetchLabPerformanceLab } from "@/lib/superadmin/labPerformance";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import { Info } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip as ChartTooltip, XAxis, YAxis } from "recharts";

const PERIODS = [
  { id: "today", label: "Today" },
  { id: "yesterday", label: "Yesterday" },
  { id: "last_7_days", label: "Last 7 days" },
  { id: "last_30_days", label: "Last 30 days" },
  { id: "this_month", label: "This month" },
  { id: "previous_month", label: "Previous month" },
  { id: "custom", label: "Custom" },
  { id: "all", label: "All dates" },
];

function rupeeLabel(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return "Not recorded";
  return `₹${Number(value).toFixed(2)}`;
}

export function SuperAdminLabPerformanceDetailPage({
  labId,
  branchId,
}: {
  labId?: string;
  branchId?: string;
}) {
  const [period, setPeriod] = useState("this_month");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [definitionsOpen, setDefinitionsOpen] = useState(false);
  const params = useMemo(
    () => ({
      period,
      date_from: period === "custom" ? dateFrom || undefined : undefined,
      date_to: period === "custom" ? dateTo || undefined : undefined,
    }),
    [period, dateFrom, dateTo],
  );
  const query = useQuery({
    queryKey: ["super-admin-lab-performance-detail", labId, branchId, params],
    queryFn: () => (branchId ? fetchLabPerformanceBranch(branchId, params) : fetchLabPerformanceLab(labId || "", params)),
    placeholderData: keepPreviousData,
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab Performance" />;
  }
  if (query.isPending && !query.data) return <div className="text-sm text-[#6B7280]">Loading lab activity…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this lab view.</div>;

  const row = query.data;
  const definitions = row.metric_definitions || {};
  const title = row.branch?.name || row.lab?.name || "Lab";
  const subtitle = row.branch ? `${row.branch.lab_name} · ${row.branch.name}` : row.lab?.name;
  const moneyTrend = (row.trends || []).map((item) => ({
    ...item,
    business_value: Number(item.business_value),
    platform_earnings: Number(item.platform_earnings),
    lab_payable: Number(item.lab_payable),
  }));

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/lab-performance/" className="text-sm text-[#6B7280] hover:underline">
          Back to lab performance
        </Link>
        <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-[#111827]">{title}</h1>
            <p className="text-sm text-[#6B7280]">{subtitle}</p>
            <p className="mt-1 text-sm font-medium text-[#111827]">{row.period.label}</p>
          </div>
          <TooltipProvider delayDuration={0}>
            <Tooltip open={definitionsOpen} onOpenChange={setDefinitionsOpen}>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  className="inline-flex items-center gap-1 rounded-md border border-[#E5E7EB] px-3 py-2 text-sm text-[#374151]"
                  aria-label="Metric definitions"
                  onClick={() => setDefinitionsOpen((value) => !value)}
                >
                  <Info className="h-4 w-4" />
                  Metric definitions
                </button>
              </TooltipTrigger>
              <TooltipContent className="max-w-md space-y-2 p-3 text-xs leading-5">
                <p>{definitions.business_value}</p>
                <p>{definitions.collected_amount}</p>
                <p>{definitions.settlement}</p>
                <p>{definitions.assignments}</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {PERIODS.map((item) => (
          <Button key={item.id} size="sm" variant={period === item.id ? "default" : "outline"} onClick={() => setPeriod(item.id)}>
            {item.label}
          </Button>
        ))}
      </div>
      {period === "custom" ? (
        <div className="flex flex-wrap gap-2">
          <Input type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} className="max-w-[180px]" />
          <Input type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} className="max-w-[180px]" />
        </div>
      ) : null}

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {[
          { label: "Assigned", value: row.stages.assigned },
          { label: "Accepted", value: row.stages.accepted },
          { label: "Rejected", value: row.stages.rejected },
          { label: "Reports ready", value: row.stages.reports_ready },
          { label: "Business value", value: rupeeLabel(row.financials.business_value) },
          { label: "Lab payable", value: rupeeLabel(row.financials.lab_payable) },
          { label: "Platform earnings", value: rupeeLabel(row.financials.platform_earnings) },
          { label: "Collected amount", value: "Not recorded" },
        ].map((card) => (
          <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
            <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
          </div>
        ))}
      </div>

      <SectionCard title="Stage funnel" subtitle="Assigned work for this lab or branch. Platform-wide unassigned orders stay on the overview.">
        <div className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-4">
          <div>Assigned: {row.stages.assigned}</div>
          <div>Pending acceptance: {row.stages.pending_acceptance}</div>
          <div>Accepted: {row.stages.accepted}</div>
          <div>Rejected: {row.stages.rejected}</div>
          <div>Home collected: {row.stages.home_collected}</div>
          <div>Visits checked in: {row.stages.visits_checked_in}</div>
          <div>Reports ready: {row.stages.reports_ready}</div>
          <div>WhatsApp logs: {row.stages.whatsapp_logs}</div>
          <div>Orders completed: {row.stages.orders_completed}</div>
          <div>Lab settlement paid: Not recorded</div>
        </div>
      </SectionCard>

      <SectionCard title="Financial trend" subtitle="Billable commercial exposure by assignment date.">
        <div className="h-72 p-4">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={moneyTrend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <ChartTooltip formatter={(value) => rupeeLabel(Number(value))} />
              <Legend />
              <Line type="monotone" dataKey="business_value" name="Business value" stroke="#111827" dot={false} />
              <Line type="monotone" dataKey="lab_payable" name="Lab payable" stroke="#2563EB" dot={false} />
              <Line type="monotone" dataKey="platform_earnings" name="Platform earnings" stroke="#059669" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      {row.branches && row.branches.length > 0 ? (
        <SectionCard title="Branches" subtitle="Branch comparison for this lab.">
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Branch</th>
                  <th className="px-4 py-3">Assigned</th>
                  <th className="px-4 py-3">Accepted</th>
                  <th className="px-4 py-3">Rejected</th>
                  <th className="px-4 py-3">Business value</th>
                  <th className="px-4 py-3">Lab payable</th>
                  <th className="px-4 py-3">Platform earnings</th>
                </tr>
              </thead>
              <tbody>
                {row.branches.map((branch) => (
                  <tr key={branch.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">
                      <Link href={branch.href} className="font-medium text-[#111827] underline">
                        {branch.name}
                      </Link>
                    </td>
                    <td className="px-4 py-3">{branch.assigned}</td>
                    <td className="px-4 py-3">{branch.accepted}</td>
                    <td className="px-4 py-3">{branch.rejected}</td>
                    <td className="px-4 py-3">{rupeeLabel(branch.business_value)}</td>
                    <td className="px-4 py-3">{rupeeLabel(branch.lab_payable)}</td>
                    <td className="px-4 py-3">{rupeeLabel(branch.platform_earnings)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>
      ) : null}
    </div>
  );
}
