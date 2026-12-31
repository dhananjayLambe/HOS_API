"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import {
  fetchLabPerformanceBranches,
  fetchLabPerformanceExceptions,
  fetchLabPerformanceFilters,
  fetchLabPerformanceFinancials,
  fetchLabPerformanceLabs,
  fetchLabPerformanceOrders,
  fetchLabPerformanceOverview,
  fetchLabPerformanceTrends,
} from "@/lib/superadmin/labPerformance";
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

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

function rateLabel(value: number | null | undefined) {
  if (value === null || value === undefined) return "—";
  return `${value}%`;
}

function rupeeLabel(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return "Not recorded";
  const amount = Number(value);
  return `₹${amount.toFixed(2)}`;
}

export function SuperAdminLabPerformancePage() {
  const [period, setPeriod] = useState("this_month");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [labId, setLabId] = useState("");
  const [branchId, setBranchId] = useState("");
  const [assignmentStatus, setAssignmentStatus] = useState("");
  const [orderStatus, setOrderStatus] = useState("");
  const [collectionMode, setCollectionMode] = useState("");
  const [orderSource, setOrderSource] = useState("");
  const [page, setPage] = useState(1);
  const [branchPage, setBranchPage] = useState(1);
  const [orderPage, setOrderPage] = useState(1);
  const [exceptionPage, setExceptionPage] = useState(1);
  const [definitionsOpen, setDefinitionsOpen] = useState(false);

  const params = useMemo(
    () => ({
      period,
      date_from: period === "custom" ? dateFrom || undefined : undefined,
      date_to: period === "custom" ? dateTo || undefined : undefined,
      lab_id: labId || undefined,
      branch_id: branchId || undefined,
      assignment_status: assignmentStatus || undefined,
      order_status: orderStatus || undefined,
      collection_mode: collectionMode || undefined,
      order_source: orderSource || undefined,
    }),
    [period, dateFrom, dateTo, labId, branchId, assignmentStatus, orderStatus, collectionMode, orderSource],
  );

  const filtersQuery = useQuery({
    queryKey: ["super-admin-lab-performance-filters"],
    queryFn: fetchLabPerformanceFilters,
    retry: false,
  });
  const overviewQuery = useQuery({
    queryKey: ["super-admin-lab-performance-overview", params],
    queryFn: () => fetchLabPerformanceOverview(params),
    retry: false,
  });
  const trendsQuery = useQuery({
    queryKey: ["super-admin-lab-performance-trends", params],
    queryFn: () => fetchLabPerformanceTrends(params),
    retry: false,
  });
  const labsQuery = useQuery({
    queryKey: ["super-admin-lab-performance-labs", params, page],
    queryFn: () => fetchLabPerformanceLabs({ ...params, page, page_size: 20 }),
    placeholderData: keepPreviousData,
    retry: false,
  });
  const branchesQuery = useQuery({
    queryKey: ["super-admin-lab-performance-branches", params, branchPage],
    queryFn: () => fetchLabPerformanceBranches({ ...params, page: branchPage, page_size: 20 }),
    placeholderData: keepPreviousData,
    retry: false,
  });
  const ordersQuery = useQuery({
    queryKey: ["super-admin-lab-performance-orders", params, orderPage],
    queryFn: () => fetchLabPerformanceOrders({ ...params, page: orderPage, page_size: 20 }),
    placeholderData: keepPreviousData,
    retry: false,
  });
  const financialsQuery = useQuery({
    queryKey: ["super-admin-lab-performance-financials", params],
    queryFn: () => fetchLabPerformanceFinancials(params),
    retry: false,
  });
  const exceptionsQuery = useQuery({
    queryKey: ["super-admin-lab-performance-exceptions", params, exceptionPage],
    queryFn: () => fetchLabPerformanceExceptions({ ...params, page: exceptionPage, page_size: 20 }),
    placeholderData: keepPreviousData,
    retry: false,
  });

  if (
    [
      filtersQuery.error,
      overviewQuery.error,
      trendsQuery.error,
      labsQuery.error,
      branchesQuery.error,
      ordersQuery.error,
      financialsQuery.error,
      exceptionsQuery.error,
    ].some(isForbidden)
  ) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab Performance" />;
  }

  const overview = overviewQuery.data;
  const stages = overview?.stages;
  const financials = overview?.financials;
  const definitions = overview?.metric_definitions || {};
  const labPages = Math.max(1, Math.ceil((labsQuery.data?.count || 0) / 20));
  const branchPages = Math.max(1, Math.ceil((branchesQuery.data?.count || 0) / 20));
  const orderPages = Math.max(1, Math.ceil((ordersQuery.data?.count || 0) / 20));
  const exceptionPages = Math.max(1, Math.ceil((exceptionsQuery.data?.count || 0) / 20));
  const visibleBranches = (filtersQuery.data?.branches || []).filter((item) => !labId || item.lab_id === labId);
  const moneyTrend = (trendsQuery.data?.results || []).map((row) => ({
    ...row,
    business_value: Number(row.business_value),
    platform_earnings: Number(row.platform_earnings),
    lab_payable: Number(row.lab_payable),
  }));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-[#111827]">Lab Performance</h1>
          <p className="text-sm text-[#6B7280]">
            Read-only stage counts and Monthly Revenue totals. Super Admin observes. Lab workflows stay unchanged.
          </p>
          <p className="mt-1 text-sm font-medium text-[#111827]">{overview?.period.label || "Loading selected period…"}</p>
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
              <p>{definitions.platform_orders}</p>
              <p>{definitions.assignments}</p>
              <p>{definitions.collections}</p>
              <p>{definitions.reports}</p>
              <p>{definitions.whatsapp}</p>
              <p>{definitions.business_value}</p>
              <p>{definitions.doctor_commission}</p>
              <p>{definitions.collected_amount}</p>
              <p>{definitions.settlement}</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </div>

      <div className="flex flex-wrap gap-2">
        {PERIODS.map((item) => (
          <Button
            key={item.id}
            size="sm"
            variant={period === item.id ? "default" : "outline"}
            onClick={() => {
              setPeriod(item.id);
              setPage(1);
              setBranchPage(1);
              setOrderPage(1);
              setExceptionPage(1);
            }}
          >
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

      <div className="flex flex-wrap gap-2">
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={labId}
          onChange={(event) => {
            setLabId(event.target.value);
            setBranchId("");
            setPage(1);
          }}
        >
          <option value="">All labs</option>
          {(filtersQuery.data?.labs || []).map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={branchId}
          onChange={(event) => {
            setBranchId(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All branches</option>
          {visibleBranches.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={assignmentStatus}
          onChange={(event) => setAssignmentStatus(event.target.value)}
        >
          <option value="">All assignment statuses</option>
          {(filtersQuery.data?.assignment_statuses || []).map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={orderStatus}
          onChange={(event) => setOrderStatus(event.target.value)}
        >
          <option value="">All order statuses</option>
          {(filtersQuery.data?.order_statuses || []).map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={collectionMode}
          onChange={(event) => setCollectionMode(event.target.value)}
        >
          <option value="">All collection modes</option>
          {(filtersQuery.data?.collection_modes || []).map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={orderSource}
          onChange={(event) => setOrderSource(event.target.value)}
        >
          <option value="">All order sources</option>
          {(filtersQuery.data?.order_sources || []).map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>

      {overviewQuery.isPending ? (
        <div className="text-sm text-[#6B7280]">Loading lab performance…</div>
      ) : overviewQuery.isError ? (
        <div className="text-sm text-red-600">Unable to load lab performance.</div>
      ) : overview && stages && financials ? (
        <>
          <SectionCard
            title="Stage funnel"
            subtitle="Each stage is its own count. Platform receipt uses order created_at. Assignment uses assigned_at. Collection, reports, and WhatsApp use their own timestamps."
          >
            <div className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-4">
              <div>Orders received from platform: {stages.platform_orders}</div>
              <div>Awaiting assignment: {stages.awaiting_assignment}</div>
              <div>No match: {stages.no_match}</div>
              <div>Unassigned orders: {stages.unassigned_orders}</div>
              <div>Assigned to lab: {stages.assigned}</div>
              <div>Pending acceptance: {stages.pending_acceptance}</div>
              <div>Lab accepted: {stages.accepted}</div>
              <div>Lab rejected: {stages.rejected}</div>
              <div>In progress: {stages.in_progress}</div>
              <div>Home collections: {stages.home_collections}</div>
              <div>Home collected: {stages.home_collected}</div>
              <div>Home pending: {stages.home_pending}</div>
              <div>Lab visits: {stages.lab_visits}</div>
              <div>Visits checked in: {stages.visits_checked_in}</div>
              <div>Visits completed: {stages.visits_completed}</div>
              <div>Visits no-show: {stages.visits_no_show}</div>
              <div>Test lines: {stages.test_lines}</div>
              <div>Test lines pending: {stages.test_lines_pending}</div>
              <div>Test lines completed: {stages.test_lines_completed}</div>
              <div>Lab executions: {stages.executions}</div>
              <div>Executions pending: {stages.executions_pending}</div>
              <div>Reports ready: {stages.reports_ready}</div>
              <div>Reports delivered: {stages.reports_delivered}</div>
              <div>Reports pending: {stages.reports_pending}</div>
              <div>Reports rejected: {stages.reports_rejected}</div>
              <div>Report delivery pending: {stages.report_delivery_pending}</div>
              <div>WhatsApp logs: {stages.whatsapp_logs}</div>
              <div>WhatsApp sent: {stages.whatsapp_sent}</div>
              <div>WhatsApp delivered: {stages.whatsapp_delivered}</div>
              <div>WhatsApp viewed: {stages.whatsapp_viewed}</div>
              <div>WhatsApp failed: {stages.whatsapp_failed}</div>
              <div>Orders completed: {stages.orders_completed}</div>
              <div>Orders partial: {stages.orders_partial}</div>
              <div>Orders cancelled: {stages.orders_cancelled}</div>
            </div>
          </SectionCard>

          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {[
              { label: "Platform orders", value: overview.kpis.platform_orders },
              { label: "Assigned", value: overview.kpis.assigned },
              { label: "Accepted", value: overview.kpis.accepted },
              { label: "Rejected", value: overview.kpis.rejected },
              { label: "Reports ready", value: overview.kpis.reports_ready },
              { label: "WhatsApp sent", value: overview.kpis.whatsapp_sent },
              { label: "Business value", value: rupeeLabel(overview.kpis.business_value) },
              { label: "Lab payable", value: rupeeLabel(overview.kpis.lab_payable) },
              { label: "Platform earnings", value: rupeeLabel(overview.kpis.platform_earnings) },
              { label: "Doctor commission", value: rupeeLabel(overview.kpis.doctor_commission) },
              { label: "Orders completed", value: overview.kpis.completed },
              { label: "Missing snapshot items", value: overview.kpis.missing_snapshot_items },
            ].map((card) => (
              <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
                <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
              </div>
            ))}
          </div>

          <SectionCard title="Operational trend" subtitle="Daily platform orders, assignments, reports ready, and WhatsApp logs. Date bases stay labelled on the API.">
            {trendsQuery.isPending ? (
              <div className="p-4 text-sm text-[#6B7280]">Loading trends…</div>
            ) : trendsQuery.isError ? (
              <div className="p-4 text-sm text-red-600">Unable to load trends.</div>
            ) : (
              <div className="h-72 p-4">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trendsQuery.data?.results || []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis allowDecimals={false} />
                    <ChartTooltip />
                    <Legend />
                    <Line type="monotone" dataKey="platform_orders" name="Platform orders" stroke="#111827" dot={false} />
                    <Line type="monotone" dataKey="assigned" name="Assigned" stroke="#2563EB" dot={false} />
                    <Line type="monotone" dataKey="accepted" name="Accepted" stroke="#059669" dot={false} />
                    <Line type="monotone" dataKey="rejected" name="Rejected" stroke="#DC2626" dot={false} />
                    <Line type="monotone" dataKey="reports_ready" name="Reports ready" stroke="#7C3AED" dot={false} />
                    <Line type="monotone" dataKey="whatsapp_logs" name="WhatsApp logs" stroke="#D97706" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </SectionCard>

          <SectionCard title="Business and platform earnings trend" subtitle="Monthly Revenue billable totals by assignment date. Stage counts do not change these amounts.">
            {trendsQuery.isPending ? (
              <div className="p-4 text-sm text-[#6B7280]">Loading financial trends…</div>
            ) : (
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
            )}
          </SectionCard>

          <SectionCard title="Financial breakdown" subtitle="Billable commercial exposure from Monthly Revenue. Actual collection and settlement stay not recorded.">
            <div className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-3">
              <div>Business value: {rupeeLabel(financials.business_value)}</div>
              <div>Lab payable: {rupeeLabel(financials.lab_payable)}</div>
              <div>Platform earnings: {rupeeLabel(financials.platform_earnings)}</div>
              <div>Doctor commission: {rupeeLabel(financials.doctor_commission)}</div>
              <div>Platform earnings per billable order: {rupeeLabel(financials.platform_earnings_per_billable_order)}</div>
              <div>Billable items: {financials.billable_items}</div>
              <div>Billable orders: {financials.billable_orders}</div>
              <div>Tests booked: {financials.tests_booked}</div>
              <div>Tests completed: {financials.tests_completed}</div>
              <div>Pending pricing items: {financials.pending_pricing_items}</div>
              <div>Split mismatch items: {financials.split_mismatch_items}</div>
              <div>Collected amount: Not recorded</div>
              <div>Lab settlement paid: Not recorded</div>
              <div className="sm:col-span-2 xl:col-span-3 text-sm text-[#6B7280]">{financials.collected_amount_note}</div>
            </div>
            {financialsQuery.data ? (
              <div className="grid gap-4 border-t border-[#E5E7EB] p-4 xl:grid-cols-2">
                <div>
                  <div className="mb-2 text-sm font-medium text-[#111827]">Tests</div>
                  {(financialsQuery.data.tests || []).length === 0 ? (
                    <div className="text-sm text-[#6B7280]">No assigned tests in this view.</div>
                  ) : (
                    <div className="space-y-1 text-sm">
                      {financialsQuery.data.tests.map((row) => (
                        <div key={row.name}>
                          {row.name}: booked {row.booked}, billable {row.billable}, {rupeeLabel(row.business_value)}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                <div>
                  <div className="mb-2 text-sm font-medium text-[#111827]">Packages</div>
                  {(financialsQuery.data.packages || []).length === 0 ? (
                    <div className="text-sm text-[#6B7280]">No assigned packages in this view.</div>
                  ) : (
                    <div className="space-y-1 text-sm">
                      {financialsQuery.data.packages.map((row) => (
                        <div key={row.name}>
                          {row.name}: booked {row.booked}, billable {row.billable}, {rupeeLabel(row.business_value)}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : null}
          </SectionCard>
        </>
      ) : null}

      <SectionCard title="Lab comparison" subtitle="Assigned work only. Unassigned platform orders stay in the funnel and exceptions.">
        {labsQuery.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading labs…</div>
        ) : labsQuery.isError ? (
          <div className="p-4 text-sm text-red-600">Unable to load lab rows.</div>
        ) : (labsQuery.data?.results || []).length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No lab assignments match this view.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Lab</th>
                    <th className="px-4 py-3">Assigned</th>
                    <th className="px-4 py-3">Accepted</th>
                    <th className="px-4 py-3">Rejected</th>
                    <th className="px-4 py-3">Acceptance</th>
                    <th className="px-4 py-3">Business value</th>
                    <th className="px-4 py-3">Lab payable</th>
                    <th className="px-4 py-3">Platform earnings</th>
                  </tr>
                </thead>
                <tbody>
                  {(labsQuery.data?.results || []).map((row) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link href={row.href} className="font-medium text-[#111827] underline">
                          {row.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{row.assigned}</td>
                      <td className="px-4 py-3">{row.accepted}</td>
                      <td className="px-4 py-3">{row.rejected}</td>
                      <td className="px-4 py-3">{rateLabel(row.acceptance_rate)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.business_value)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.lab_payable)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.platform_earnings)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between p-4 text-sm">
              <span>
                Page {page} of {labPages}
              </span>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>
                  Previous
                </Button>
                <Button size="sm" variant="outline" disabled={page >= labPages} onClick={() => setPage((value) => value + 1)}>
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </SectionCard>

      <SectionCard title="Branch comparison" subtitle="Assignments are attributed by lab branch.">
        {branchesQuery.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading branches…</div>
        ) : (branchesQuery.data?.results || []).length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No branch assignments match this view.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Branch</th>
                    <th className="px-4 py-3">Lab</th>
                    <th className="px-4 py-3">Assigned</th>
                    <th className="px-4 py-3">Accepted</th>
                    <th className="px-4 py-3">Rejected</th>
                    <th className="px-4 py-3">Business value</th>
                    <th className="px-4 py-3">Lab payable</th>
                    <th className="px-4 py-3">Platform earnings</th>
                  </tr>
                </thead>
                <tbody>
                  {(branchesQuery.data?.results || []).map((row) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link href={row.href} className="font-medium text-[#111827] underline">
                          {row.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{row.lab_name}</td>
                      <td className="px-4 py-3">{row.assigned}</td>
                      <td className="px-4 py-3">{row.accepted}</td>
                      <td className="px-4 py-3">{row.rejected}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.business_value)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.lab_payable)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.platform_earnings)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between p-4 text-sm">
              <span>
                Page {branchPage} of {branchPages}
              </span>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={branchPage <= 1}
                  onClick={() => setBranchPage((value) => Math.max(1, value - 1))}
                >
                  Previous
                </Button>
                <Button size="sm" variant="outline" disabled={branchPage >= branchPages} onClick={() => setBranchPage((value) => value + 1)}>
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </SectionCard>

      <SectionCard title="Assigned orders" subtitle="Patient identifiers stay out of this list. Amounts are billable commercial exposure.">
        {ordersQuery.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading orders…</div>
        ) : (ordersQuery.data?.results || []).length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No assigned orders match this view.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Lab</th>
                    <th className="px-4 py-3">Branch</th>
                    <th className="px-4 py-3">Assignment</th>
                    <th className="px-4 py-3">Order status</th>
                    <th className="px-4 py-3">Business value</th>
                    <th className="px-4 py-3">Lab payable</th>
                    <th className="px-4 py-3">Platform earnings</th>
                  </tr>
                </thead>
                <tbody>
                  {(ordersQuery.data?.results || []).map((row) => (
                    <tr key={row.assignment_id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">{row.order_number}</td>
                      <td className="px-4 py-3">{row.lab_name}</td>
                      <td className="px-4 py-3">{row.branch_name}</td>
                      <td className="px-4 py-3">{row.assignment_status}</td>
                      <td className="px-4 py-3">{row.order_status}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.business_value)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.lab_payable)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.platform_earnings)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between p-4 text-sm">
              <span>
                Page {orderPage} of {orderPages}
              </span>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={orderPage <= 1}
                  onClick={() => setOrderPage((value) => Math.max(1, value - 1))}
                >
                  Previous
                </Button>
                <Button size="sm" variant="outline" disabled={orderPage >= orderPages} onClick={() => setOrderPage((value) => value + 1)}>
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </SectionCard>

      <SectionCard title="Exceptions" subtitle="Unassigned platform orders, missing snapshots, split mismatches, incomplete packages, and failed delivery stay visible.">
        {exceptionsQuery.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading exceptions…</div>
        ) : (exceptionsQuery.data?.results || []).length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No exceptions match this view.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Item</th>
                    <th className="px-4 py-3">Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {(exceptionsQuery.data?.results || []).map((row, index) => (
                    <tr key={`${row.type}-${row.order_number}-${index}`} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">{row.type}</td>
                      <td className="px-4 py-3">{row.order_number}</td>
                      <td className="px-4 py-3">{row.item || "—"}</td>
                      <td className="px-4 py-3">{row.detail}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between p-4 text-sm">
              <span>
                Page {exceptionPage} of {exceptionPages}
              </span>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={exceptionPage <= 1}
                  onClick={() => setExceptionPage((value) => Math.max(1, value - 1))}
                >
                  Previous
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={exceptionPage >= exceptionPages}
                  onClick={() => setExceptionPage((value) => value + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </SectionCard>
    </div>
  );
}
