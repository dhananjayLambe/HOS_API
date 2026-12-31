"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminRoutingExceptions,
  fetchSuperAdminRoutingLabs,
  fetchSuperAdminRoutingOverview,
  fetchSuperAdminRoutingPincodes,
  fetchSuperAdminRoutingRuns,
  type SuperAdminRoutingRunRow,
  type SuperAdminUnstartedOrder,
} from "@/lib/superadmin/assignments";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

type RoutingTab = "overview" | "pincodes" | "history" | "labs" | "exceptions";

const TABS: Array<{ id: RoutingTab; label: string }> = [
  { id: "overview", label: "Routing Overview" },
  { id: "pincodes", label: "Pincode Serviceability" },
  { id: "history", label: "Routing History" },
  { id: "labs", label: "Lab and Branch Performance" },
  { id: "exceptions", label: "Routing Exceptions" },
];

const QUEUE_LABELS: Record<string, string> = {
  no_match_found: "No match found",
  routing_failed: "Routing failed",
  routing_pending: "Routing pending",
  lab_rejected: "Lab rejected",
  missing_pincode: "Missing pincode",
  data_inconsistency: "Data inconsistency",
  routing_not_started: "Routing not started",
};

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

function formatWhen(value: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function isUnstarted(row: SuperAdminRoutingRunRow | SuperAdminUnstartedOrder): row is SuperAdminUnstartedOrder {
  return "order_id" in row && !("routing_status" in row);
}

function RunTable({ rows }: { rows: SuperAdminRoutingRunRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No routing runs match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Pincode</th>
            <th className="px-4 py-3">Routing</th>
            <th className="px-4 py-3">Selected lab</th>
            <th className="px-4 py-3">Lab acceptance</th>
            <th className="px-4 py-3">Why unrouted</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{row.order_number || "—"}</div>
                <div className="text-xs text-[#6B7280]">{formatWhen(row.started_at)}</div>
              </td>
              <td className="px-4 py-3">
                <div>{row.patient_name || "—"}</div>
                <div className="text-xs text-[#6B7280]">{row.patient_phone || "—"}</div>
              </td>
              <td className="px-4 py-3">
                <div>{row.resolved_pincode || "unknown"}</div>
                <div className="text-xs text-[#6B7280]">{row.resolved_location_source || "—"}</div>
              </td>
              <td className="px-4 py-3">{row.routing_status}</td>
              <td className="px-4 py-3">
                <div>{row.selected_lab_name || "—"}</div>
                <div className="text-xs text-[#6B7280]">{row.selected_branch_name || "—"}</div>
              </td>
              <td className="px-4 py-3">{row.lab_assignment_status || "—"}</td>
              <td className="px-4 py-3">
                {row.routing_status === "no_match_found"
                  ? row.primary_no_match_reason?.label || row.reason_status
                  : row.routing_status === "failed"
                    ? row.error_message || "reason not recorded"
                    : "—"}
              </td>
              <td className="px-4 py-3">
                <Link href={`/super-admin-dashboard/assignments/runs/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
                  View routing
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SuperAdminAssignmentsPage() {
  const [tab, setTab] = useState<RoutingTab>("overview");
  const [period, setPeriod] = useState("all");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [queue, setQueue] = useState("no_match_found");

  const periodParam = period === "all" ? undefined : period;
  const overviewQuery = useQuery({
    queryKey: ["super-admin-routing-overview", period],
    queryFn: () => fetchSuperAdminRoutingOverview({ period: periodParam }),
    retry: false,
  });
  const historyQuery = useQuery({
    queryKey: ["super-admin-routing-runs", search, period, status, page],
    queryFn: () =>
      fetchSuperAdminRoutingRuns({
        search: search || undefined,
        period: periodParam,
        status: status || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "history",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const pincodeQuery = useQuery({
    queryKey: ["super-admin-routing-pincodes", period],
    queryFn: () => fetchSuperAdminRoutingPincodes({ period: periodParam, page_size: 50 }),
    enabled: tab === "pincodes",
    retry: false,
  });
  const labsQuery = useQuery({
    queryKey: ["super-admin-routing-labs", period],
    queryFn: () => fetchSuperAdminRoutingLabs({ period: periodParam, page_size: 50 }),
    enabled: tab === "labs",
    retry: false,
  });
  const exceptionsQuery = useQuery({
    queryKey: ["super-admin-routing-exceptions", queue, period],
    queryFn: () => fetchSuperAdminRoutingExceptions({ queue, period: periodParam, page_size: 50 }),
    enabled: tab === "exceptions",
    retry: false,
  });

  const overview = overviewQuery.data;
  const countCards = useMemo(
    () => [
      { label: "Routing requests", value: overview?.routing_requests ?? 0 },
      { label: "Assigned", value: overview?.assigned ?? 0 },
      { label: "No match found", value: overview?.no_match_found ?? 0 },
      { label: "Failed", value: overview?.failed ?? 0 },
      { label: "Lab accepted", value: overview?.lab_accepted ?? 0 },
      { label: "Lab rejected", value: overview?.lab_rejected ?? 0 },
      { label: "Routing not started", value: overview?.routing_not_started ?? 0 },
      { label: "Pending routing", value: overview?.pending ?? 0 },
    ],
    [overview],
  );

  if (overviewQuery.isError && isForbidden(overviewQuery.error)) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab Assignments and Routing" />;
  }

  const historyPages = Math.max(1, Math.ceil((historyQuery.data?.count ?? 0) / 20));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Lab Assignments and Routing</h1>
        <p className="text-sm text-[#6B7280]">
          Routing control room. See why a lab was selected, which branches were considered, and why routing found no lab.
        </p>
      </div>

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
          <div className="text-sm text-[#6B7280]">Loading routing overview…</div>
        ) : overviewQuery.isError ? (
          <div className="text-sm text-red-600">Unable to load routing overview.</div>
        ) : (
          <>
            <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-4">
              {countCards.map((card) => (
                <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                  <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
                  <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
                </div>
              ))}
            </div>
            <SectionCard title="Why routing found no lab" subtitle="Reason counts come from stored no-match summaries. A branch can have more than one reason.">
              {(overview?.no_match_reason_histogram || []).length === 0 ? (
                <div className="p-4 text-sm text-[#6B7280]">No stored no-match reasons in this period.</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full text-sm">
                    <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                      <tr>
                        <th className="px-4 py-3">Reason</th>
                        <th className="px-4 py-3">Count</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(overview?.no_match_reason_histogram || []).map((row) => (
                        <tr key={row.code} className="border-t border-[#E5E7EB]">
                          <td className="px-4 py-3">
                            <div>{row.label}</div>
                            <div className="text-xs text-[#6B7280]">{row.code}</div>
                          </td>
                          <td className="px-4 py-3">{row.count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </SectionCard>
            <SectionCard title="Location source" subtitle="Historical pincode stays on the routing run. Source is shown with the pincode.">
              <div className="grid gap-3 p-4 md:grid-cols-3">
                {Object.entries(overview?.location_sources || {}).map(([source, count]) => (
                  <div key={source} className="rounded-xl border border-[#E5E7EB] p-3">
                    <div className="text-xs uppercase tracking-wide text-[#6B7280]">{source}</div>
                    <div className="mt-1 text-lg font-semibold">{count}</div>
                  </div>
                ))}
              </div>
            </SectionCard>
          </>
        )
      ) : null}

      {tab === "history" ? (
        <SectionCard title="Routing history" subtitle="Each row is one routing attempt. Lab acceptance stays separate from the routing winner.">
          <div className="flex flex-wrap gap-3 p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order, patient, or pincode" className="max-w-sm" />
            <select
              className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="">All routing statuses</option>
              <option value="completed">completed</option>
              <option value="no_match_found">no_match_found</option>
              <option value="failed">failed</option>
              <option value="pending">pending</option>
              <option value="running">running</option>
            </select>
          </div>
          {historyQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading routing history…</div>
          ) : historyQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load routing history.</div>
          ) : (
            <>
              <RunTable rows={historyQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {historyPages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= historyPages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "pincodes" ? (
        <SectionCard title="Pincode serviceability" subtitle="Counts use the historical resolved pincode from each routing run.">
          {pincodeQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading pincode coverage…</div>
          ) : pincodeQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load pincode coverage.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Pincode</th>
                    <th className="px-4 py-3">Place</th>
                    <th className="px-4 py-3">Requests</th>
                    <th className="px-4 py-3">Assigned</th>
                    <th className="px-4 py-3">No match</th>
                    <th className="px-4 py-3">Failed</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(pincodeQuery.data?.results || []).map((row) => (
                    <tr key={row.pincode} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">{row.pincode}</td>
                      <td className="px-4 py-3">
                        {row.city || "—"}
                        {row.state ? `, ${row.state}` : ""}
                        <div className="text-xs text-[#6B7280]">{row.place_source || "—"}</div>
                      </td>
                      <td className="px-4 py-3">{row.routing_requests}</td>
                      <td className="px-4 py-3">{row.assigned}</td>
                      <td className="px-4 py-3">{row.no_match_found}</td>
                      <td className="px-4 py-3">{row.failed}</td>
                      <td className="px-4 py-3">
                        <Link href={`/super-admin-dashboard/assignments/pincodes/${row.pincode}/`} className="underline">
                          View pincode
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      ) : null}

      {tab === "labs" ? (
        <SectionCard title="Lab and branch performance" subtitle="Selected counts use routing winners. Accepted and rejected counts use lab assignment status.">
          {labsQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading lab routing stats…</div>
          ) : labsQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load lab routing stats.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Lab</th>
                    <th className="px-4 py-3">Considered</th>
                    <th className="px-4 py-3">Selected</th>
                    <th className="px-4 py-3">Accepted</th>
                    <th className="px-4 py-3">Rejected</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(labsQuery.data?.results || []).map((row) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">{row.name}</td>
                      <td className="px-4 py-3">{row.considered}</td>
                      <td className="px-4 py-3">{row.selected}</td>
                      <td className="px-4 py-3">{row.lab_accepted}</td>
                      <td className="px-4 py-3">{row.lab_rejected}</td>
                      <td className="px-4 py-3">
                        <Link href={`/super-admin-dashboard/assignments/labs/${row.id}/`} className="underline">
                          View lab
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      ) : null}

      {tab === "exceptions" ? (
        <SectionCard title="Routing exceptions" subtitle="Automatic reroute is not implemented. Rejected assignments stay visible here.">
          <div className="flex flex-wrap gap-2 p-4">
            {Object.keys(QUEUE_LABELS).map((key) => (
              <Button key={key} size="sm" variant={queue === key ? "default" : "outline"} onClick={() => setQueue(key)}>
                {QUEUE_LABELS[key]}
                {exceptionsQuery.data?.queues?.[key] != null ? ` (${exceptionsQuery.data.queues[key]})` : ""}
              </Button>
            ))}
          </div>
          {exceptionsQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading routing exceptions…</div>
          ) : exceptionsQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load routing exceptions.</div>
          ) : queue === "routing_not_started" ? (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Patient</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Reason</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(exceptionsQuery.data?.results || []).map((row) => {
                    if (!isUnstarted(row)) return null;
                    return (
                      <tr key={row.order_id} className="border-t border-[#E5E7EB]">
                        <td className="px-4 py-3">{row.order_number}</td>
                        <td className="px-4 py-3">
                          {row.patient_name || "—"}
                          <div className="text-xs text-[#6B7280]">{row.patient_phone || "—"}</div>
                        </td>
                        <td className="px-4 py-3">{row.order_routing_status}</td>
                        <td className="px-4 py-3">{row.reason}</td>
                        <td className="px-4 py-3">
                          <Link href={row.order_href} className="underline">
                            View order tracking
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <RunTable rows={(exceptionsQuery.data?.results || []).filter((row): row is SuperAdminRoutingRunRow => !isUnstarted(row))} />
          )}
        </SectionCard>
      ) : null}
    </div>
  );
}
