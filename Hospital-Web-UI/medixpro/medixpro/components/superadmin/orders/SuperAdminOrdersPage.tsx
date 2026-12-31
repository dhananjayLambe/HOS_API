"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminOrderLabs,
  fetchSuperAdminOrderLookup,
  fetchSuperAdminOrderOverview,
  fetchSuperAdminOrders,
  fetchSuperAdminPendingActions,
  type SuperAdminOrderLookupMatch,
  type SuperAdminOrderRow,
} from "@/lib/superadmin/orders";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

type OrderTab = "overview" | "directory" | "labs" | "pending";

const TABS: Array<{ id: OrderTab; label: string }> = [
  { id: "overview", label: "Overview" },
  { id: "directory", label: "All Orders" },
  { id: "labs", label: "Lab-wise Monitoring" },
  { id: "pending", label: "Pending Actions" },
];

const QUEUE_LABELS: Record<string, string> = {
  awaiting_assignment: "Awaiting assignment",
  routing_failed: "Routing failed",
  awaiting_lab_acceptance: "Awaiting lab acceptance",
  collection_confirmation_pending: "Collection confirmation pending",
  collection_failed: "Collection failed",
  sample_not_received: "Sample not received",
  processing_overdue: "Processing overdue",
  report_overdue: "Report overdue",
  report_ready_not_delivered: "Report ready not delivered",
  partial_orders: "Partial orders",
};

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

function formatWhen(value: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function OrderTable({ rows }: { rows: SuperAdminOrderRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No orders match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Lab / branch</th>
            <th className="px-4 py-3">Tests</th>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Routing</th>
            <th className="px-4 py-3">Collection</th>
            <th className="px-4 py-3">Report</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{row.order_number}</div>
                <div className="text-xs text-[#6B7280]">{formatWhen(row.created_at)}</div>
              </td>
              <td className="px-4 py-3">
                <div>{row.patient_name || "—"}</div>
                <div className="text-xs text-[#6B7280]">
                  {row.patient_id || "—"} · {row.patient_relation || "—"} · {row.mobile || "—"}
                </div>
              </td>
              <td className="px-4 py-3">
                <div>{row.lab_name || "Unassigned"}</div>
                <div className="text-xs text-[#6B7280]">{row.branch_name || "—"}</div>
              </td>
              <td className="px-4 py-3">{row.test_names.join(", ") || row.test_count}</td>
              <td className="px-4 py-3">{row.order_status}</td>
              <td className="px-4 py-3">{row.routing_status}</td>
              <td className="px-4 py-3">{row.collection_status || row.collection_mode || "—"}</td>
              <td className="px-4 py-3">
                {row.report_status}
                {row.report_overdue ? <div className="text-xs text-red-600">Overdue</div> : null}
              </td>
              <td className="px-4 py-3">
                <Link href={`/super-admin-dashboard/orders/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
                  View order tracking
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SuperAdminOrdersPage() {
  const [tab, setTab] = useState<OrderTab>("overview");
  const [search, setSearch] = useState("");
  const [period, setPeriod] = useState("all");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [mobile, setMobile] = useState("");
  const [lookupMobile, setLookupMobile] = useState("");
  const [selectedAccount, setSelectedAccount] = useState<string | undefined>();
  const [queue, setQueue] = useState("awaiting_lab_acceptance");
  const [labFilter, setLabFilter] = useState("");

  const overviewQuery = useQuery({
    queryKey: ["super-admin-orders-overview", period],
    queryFn: () => fetchSuperAdminOrderOverview({ period: period === "all" ? undefined : period }),
    retry: false,
  });
  const directoryQuery = useQuery({
    queryKey: ["super-admin-orders", search, period, status, labFilter, page],
    queryFn: () =>
      fetchSuperAdminOrders({
        search: search || undefined,
        period: period === "all" ? undefined : period,
        status: status || undefined,
        lab: labFilter || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "directory",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const lookupQuery = useQuery({
    queryKey: ["super-admin-orders-lookup", lookupMobile, selectedAccount],
    queryFn: () => fetchSuperAdminOrderLookup({ mobile: lookupMobile, account_id: selectedAccount }),
    enabled: Boolean(lookupMobile),
    retry: false,
  });
  const labsQuery = useQuery({
    queryKey: ["super-admin-orders-labs", period],
    queryFn: () => fetchSuperAdminOrderLabs({ period: period === "all" ? undefined : period, page_size: 50 }),
    enabled: tab === "labs",
    retry: false,
  });
  const pendingQuery = useQuery({
    queryKey: ["super-admin-orders-pending", queue, period],
    queryFn: () =>
      fetchSuperAdminPendingActions({
        queue,
        period: period === "all" ? undefined : period,
        page_size: 50,
      }),
    enabled: tab === "pending",
    retry: false,
  });

  const overview = overviewQuery.data;
  const countCards = useMemo(
    () => [
      { label: "Total orders", value: overview?.total_orders ?? 0 },
      { label: "Awaiting assignment", value: overview?.awaiting_assignment ?? 0 },
      { label: "Pending lab acceptance", value: overview?.pending_lab_acceptance ?? 0 },
      { label: "Collection pending", value: overview?.sample_collection_pending ?? 0 },
      { label: "In processing", value: overview?.in_processing ?? 0 },
      { label: "Reports ready", value: overview?.reports_ready ?? 0 },
      { label: "Partial", value: overview?.partially_completed ?? 0 },
      { label: "Completed", value: overview?.completed ?? 0 },
      { label: "Cancelled", value: overview?.cancelled ?? 0 },
    ],
    [overview],
  );

  if (overviewQuery.isError && isForbidden(overviewQuery.error)) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Orders" />;
  }

  const directoryPages = Math.max(1, Math.ceil((directoryQuery.data?.count ?? 0) / 20));
  const lookup = lookupQuery.data;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Orders</h1>
        <p className="text-sm text-[#6B7280]">
          Diagnostic operations control room. Search a patient mobile number, then open order tracking.
        </p>
      </div>

      <SectionCard title="Patient mobile lookup" subtitle="Enter the registered mobile number to identify the patient and list every order.">
        <form
          className="flex flex-wrap gap-3 p-4"
          onSubmit={(event) => {
            event.preventDefault();
            setSelectedAccount(undefined);
            setLookupMobile(mobile.trim());
          }}
        >
          <Input
            value={mobile}
            onChange={(event) => setMobile(event.target.value)}
            placeholder="Patient mobile number"
            className="max-w-sm"
          />
          <Button type="submit">Find patient orders</Button>
        </form>
        {lookupQuery.isFetching ? <div className="px-4 pb-4 text-sm text-[#6B7280]">Looking up patient…</div> : null}
        {lookupQuery.isError ? <div className="px-4 pb-4 text-sm text-red-600">Unable to look up this mobile number.</div> : null}
        {lookupMobile && lookup && lookup.matches.length === 0 ? (
          <div className="px-4 pb-4 text-sm text-[#6B7280]">No patient account matches this mobile number.</div>
        ) : null}
        {lookup && lookup.matches.length > 1 && !lookup.account ? (
          <div className="space-y-2 px-4 pb-4">
            <div className="text-sm text-[#111827]">More than one account matches. Select the patient account to continue.</div>
            {lookup.matches.map((match: SuperAdminOrderLookupMatch) => (
              <button
                key={match.account_id}
                type="button"
                className="block w-full rounded-xl border border-[#E5E7EB] p-3 text-left"
                onClick={() => setSelectedAccount(match.account_id)}
              >
                <div className="font-medium">{match.name || "Unnamed patient"}</div>
                <div className="text-xs text-[#6B7280]">
                  {match.patient_id || "No patient ID"} · {match.mobile} · {match.total_orders} orders
                </div>
              </button>
            ))}
          </div>
        ) : null}
        {lookup?.account ? (
          <div className="space-y-3 px-4 pb-4">
            <div className="grid gap-3 md:grid-cols-4">
              <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                <div className="text-xs uppercase tracking-wide text-[#6B7280]">Patient</div>
                <div className="mt-1 text-lg font-semibold">{lookup.account.name || "—"}</div>
              </div>
              <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                <div className="text-xs uppercase tracking-wide text-[#6B7280]">Mobile</div>
                <div className="mt-1 text-lg font-semibold">{lookup.account.mobile || "—"}</div>
              </div>
              <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                <div className="text-xs uppercase tracking-wide text-[#6B7280]">Total orders</div>
                <div className="mt-1 text-lg font-semibold">{lookup.account.total_orders}</div>
              </div>
              <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                <div className="text-xs uppercase tracking-wide text-[#6B7280]">Active orders</div>
                <div className="mt-1 text-lg font-semibold">{lookup.account.active_orders}</div>
              </div>
            </div>
            <OrderTable rows={lookup.orders} />
          </div>
        ) : null}
      </SectionCard>

      <div className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <Button
            key={item.id}
            variant={tab === item.id ? "default" : "outline"}
            size="sm"
            onClick={() => {
              setTab(item.id);
              setPage(1);
            }}
          >
            {item.label}
          </Button>
        ))}
      </div>

      <div className="flex flex-wrap gap-2">
        {["all", "today", "yesterday", "week", "month", "last_month"].map((item) => (
          <Button key={item} size="sm" variant={period === item ? "default" : "outline"} onClick={() => setPeriod(item)}>
            {item.replace("_", " ")}
          </Button>
        ))}
      </div>

      {tab === "overview" ? (
        overviewQuery.isPending ? (
          <div className="text-sm text-[#6B7280]">Loading order overview…</div>
        ) : overviewQuery.isError ? (
          <div className="text-sm text-red-600">Unable to load order overview.</div>
        ) : (
          <>
            <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-5">
              {countCards.map((card) => (
                <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                  <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
                  <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
                </div>
              ))}
            </div>
            <SectionCard title="Lab summary" subtitle="Operational order counts by laboratory.">
              {(overview?.lab_summary ?? []).length === 0 ? (
                <div className="p-4 text-sm text-[#6B7280]">No lab-assigned orders yet.</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm">
                    <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                      <tr>
                        <th className="px-4 py-3">Lab</th>
                        <th className="px-4 py-3">Total</th>
                        <th className="px-4 py-3">Processing</th>
                        <th className="px-4 py-3">Completed</th>
                        <th className="px-4 py-3">Pending</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(overview?.lab_summary ?? []).map((row) => (
                        <tr key={row.id} className="border-t border-[#E5E7EB]">
                          <td className="px-4 py-3">
                            <Link href={`/super-admin-dashboard/orders/labs/${row.id}/`} className="underline">
                              {row.name}
                            </Link>
                          </td>
                          <td className="px-4 py-3">{row.total}</td>
                          <td className="px-4 py-3">{row.processing}</td>
                          <td className="px-4 py-3">{row.completed}</td>
                          <td className="px-4 py-3">{row.pending}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </SectionCard>
          </>
        )
      ) : null}

      {tab === "directory" ? (
        <SectionCard title="All orders" subtitle="Search by order number, mobile, patient, lab, branch, or doctor.">
          <div className="grid gap-3 p-4 md:grid-cols-3">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search orders" />
            <Input value={status} onChange={(event) => setStatus(event.target.value)} placeholder="Order status" />
            <Input value={labFilter} onChange={(event) => setLabFilter(event.target.value)} placeholder="Lab ID" />
          </div>
          {directoryQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading orders…</div>
          ) : directoryQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load orders.</div>
          ) : (
            <>
              <OrderTable rows={directoryQuery.data?.results ?? []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {directoryPages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={page >= directoryPages}
                    onClick={() => setPage((value) => value + 1)}
                  >
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "labs" ? (
        <SectionCard title="Lab-wise monitoring" subtitle="Acceptance, processing, completion, and overdue counts by laboratory.">
          {labsQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading lab monitoring…</div>
          ) : labsQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load lab monitoring.</div>
          ) : (labsQuery.data?.results ?? []).length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No laboratory order activity yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Lab</th>
                    <th className="px-4 py-3">Total</th>
                    <th className="px-4 py-3">Pending acceptance</th>
                    <th className="px-4 py-3">Processing</th>
                    <th className="px-4 py-3">Completed</th>
                    <th className="px-4 py-3">Overdue</th>
                    <th className="px-4 py-3">Avg report hours</th>
                  </tr>
                </thead>
                <tbody>
                  {(labsQuery.data?.results ?? []).map((row) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link href={`/super-admin-dashboard/orders/labs/${row.id}/`} className="underline">
                          {row.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{row.total}</td>
                      <td className="px-4 py-3">{row.pending_acceptance}</td>
                      <td className="px-4 py-3">{row.processing}</td>
                      <td className="px-4 py-3">{row.completed}</td>
                      <td className="px-4 py-3">{row.report_overdue}</td>
                      <td className="px-4 py-3">{row.avg_report_hours ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      ) : null}

      {tab === "pending" ? (
        <SectionCard title="Pending actions" subtitle="Orders that still need a laboratory or support follow-up.">
          <div className="flex flex-wrap gap-2 p-4">
            {Object.entries(QUEUE_LABELS).map(([key, label]) => (
              <Button key={key} size="sm" variant={queue === key ? "default" : "outline"} onClick={() => setQueue(key)}>
                {label}
                {pendingQuery.data?.queues?.[key] != null ? ` (${pendingQuery.data.queues[key]})` : ""}
              </Button>
            ))}
          </div>
          {pendingQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading pending actions…</div>
          ) : pendingQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load pending actions.</div>
          ) : (
            <OrderTable rows={pendingQuery.data?.results ?? []} />
          )}
        </SectionCard>
      ) : null}
    </div>
  );
}
