"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminExecutions,
  fetchSuperAdminReportDeliveries,
  fetchSuperAdminReportExceptions,
  fetchSuperAdminReportOverview,
  fetchSuperAdminReports,
  type SuperAdminDeliveryRow,
  type SuperAdminExecutionRow,
  type SuperAdminReportRow,
} from "@/lib/superadmin/reports";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

type ReportTab = "overview" | "executions" | "reports" | "deliveries" | "exceptions";

const TABS: Array<{ id: ReportTab; label: string }> = [
  { id: "overview", label: "Overview" },
  { id: "executions", label: "Test Execution" },
  { id: "reports", label: "Reports" },
  { id: "deliveries", label: "Report Delivery" },
  { id: "exceptions", label: "Exceptions" },
];

const QUEUE_LABELS: Record<string, string> = {
  execution_without_report: "Execution with no report",
  report_pending_upload: "Pending upload",
  ready_without_primary_artifact: "Ready without primary file",
  failed_delivery: "Failed delivery",
  missing_timestamps: "Missing timestamps",
};

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

function display(value: string | null | undefined) {
  return value || "—";
}

function ExecutionTable({ rows }: { rows: SuperAdminExecutionRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No test executions match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Lab</th>
            <th className="px-4 py-3">Execution</th>
            <th className="px-4 py-3">Report lifecycle</th>
            <th className="px-4 py-3">Report delivery</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{display(row.order_number)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.test_name)}</div>
                {row.order_href ? (
                  <Link href={row.order_href} className="text-xs text-[#6B7280] underline">
                    Open order
                  </Link>
                ) : null}
              </td>
              <td className="px-4 py-3">
                <div>{display(row.patient_name)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.patient_phone)}</div>
              </td>
              <td className="px-4 py-3">
                <div>{display(row.lab_name)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.branch_name)}</div>
              </td>
              <td className="px-4 py-3">{row.execution_status}</td>
              <td className="px-4 py-3">{row.report_status}</td>
              <td className="px-4 py-3">{row.report_delivery_status}</td>
              <td className="px-4 py-3">
                <Link href={`/super-admin-dashboard/reports/executions/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
                  View execution
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ReportTable({ rows }: { rows: SuperAdminReportRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No active reports match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Lab</th>
            <th className="px-4 py-3">Lifecycle</th>
            <th className="px-4 py-3">Delivery status</th>
            <th className="px-4 py-3">Primary file</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{display(row.order_number)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.test_name)}</div>
              </td>
              <td className="px-4 py-3">
                <div>{display(row.patient_name)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.patient_phone)}</div>
              </td>
              <td className="px-4 py-3">
                <div>{row.lab_name}</div>
                <div className="text-xs text-[#6B7280]">{row.branch_name}</div>
              </td>
              <td className="px-4 py-3">{row.status}</td>
              <td className="px-4 py-3">{row.delivery_status}</td>
              <td className="px-4 py-3">{row.has_usable_primary_artifact ? row.primary_artifact_filename : "Not recorded"}</td>
              <td className="px-4 py-3">
                <Link href={`/super-admin-dashboard/reports/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
                  View report
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DeliveryTable({ rows }: { rows: SuperAdminDeliveryRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No delivery logs match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Channel</th>
            <th className="px-4 py-3">Log status</th>
            <th className="px-4 py-3">Report lifecycle</th>
            <th className="px-4 py-3">Report delivery</th>
            <th className="px-4 py-3">Recipient</th>
            <th className="px-4 py-3">Failure</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{display(row.order_number)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.test_name)}</div>
              </td>
              <td className="px-4 py-3">{row.delivery_channel}</td>
              <td className="px-4 py-3">{row.delivery_status}</td>
              <td className="px-4 py-3">{row.report_status}</td>
              <td className="px-4 py-3">{row.report_delivery_status}</td>
              <td className="px-4 py-3">{row.recipient}</td>
              <td className="px-4 py-3">{row.failure_reason}</td>
              <td className="px-4 py-3">
                {row.report_href ? (
                  <Link href={row.report_href} className="text-sm font-medium text-[#111827] underline">
                    View report
                  </Link>
                ) : (
                  "—"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SuperAdminReportsPage() {
  const [tab, setTab] = useState<ReportTab>("overview");
  const [period, setPeriod] = useState("all");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [deliveryStatus, setDeliveryStatus] = useState("");
  const [page, setPage] = useState(1);
  const [queue, setQueue] = useState("execution_without_report");

  const periodParam = period === "all" ? undefined : period;
  const overviewQuery = useQuery({
    queryKey: ["super-admin-report-overview", period],
    queryFn: () => fetchSuperAdminReportOverview({ period: periodParam }),
    retry: false,
  });
  const executionQuery = useQuery({
    queryKey: ["super-admin-report-executions", search, period, status, page],
    queryFn: () =>
      fetchSuperAdminExecutions({
        search: search || undefined,
        period: periodParam,
        status: status || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "executions",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const reportQuery = useQuery({
    queryKey: ["super-admin-reports", search, period, status, deliveryStatus, page],
    queryFn: () =>
      fetchSuperAdminReports({
        search: search || undefined,
        period: periodParam,
        status: status || undefined,
        delivery_status: deliveryStatus || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "reports",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const deliveryQuery = useQuery({
    queryKey: ["super-admin-report-deliveries", search, period, status, page],
    queryFn: () =>
      fetchSuperAdminReportDeliveries({
        search: search || undefined,
        period: periodParam,
        status: status || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "deliveries",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const exceptionsQuery = useQuery({
    queryKey: ["super-admin-report-exceptions", queue, period],
    queryFn: () => fetchSuperAdminReportExceptions({ queue, period: periodParam, page_size: 50 }),
    enabled: tab === "exceptions",
    retry: false,
  });

  const overview = overviewQuery.data;
  const countCards = useMemo(
    () => [
      { label: "Test executions", value: overview?.total_executions ?? 0 },
      { label: "Pending executions", value: overview?.pending_executions ?? 0 },
      { label: "Active reports", value: overview?.active_reports ?? 0 },
      { label: "Reports ready", value: overview?.reports_ready ?? 0 },
      { label: "Reports delivered", value: overview?.reports_delivered ?? 0 },
      { label: "Report delivery pending", value: overview?.report_delivery_pending ?? 0 },
      { label: "Delivery logs", value: overview?.delivery_logs ?? 0 },
      { label: "Open report queue", value: overview?.open_reports_queue ?? 0 },
    ],
    [overview],
  );

  if (overviewQuery.isError && isForbidden(overviewQuery.error)) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Test Execution and Reports" />;
  }

  const executionPages = Math.max(1, Math.ceil((executionQuery.data?.count ?? 0) / 20));
  const reportPages = Math.max(1, Math.ceil((reportQuery.data?.count ?? 0) / 20));
  const deliveryPages = Math.max(1, Math.ceil((deliveryQuery.data?.count ?? 0) / 20));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Test Execution and Reports</h1>
        <p className="text-sm text-[#6B7280]">
          Read-only monitoring of test executions, active reports, and delivery logs. Lab Admin continues to upload, correct, and deliver reports.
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
              setStatus("");
              setDeliveryStatus("");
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
          <div className="text-sm text-[#6B7280]">Loading report overview…</div>
        ) : overviewQuery.isError ? (
          <div className="text-sm text-red-600">Unable to load report overview.</div>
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
            <SectionCard
              title="Count sources"
              subtitle={`Executions use ${overview?.date_fields.executions}. Reports use ${overview?.date_fields.reports}. Delivery logs use ${overview?.date_fields.deliveries}.`}
            >
              <div className="space-y-2 p-4 text-sm text-[#374151]">
                <div>Test executions: {overview?.count_sources.total_executions}</div>
                <div>Active reports: {overview?.count_sources.active_reports}</div>
                <div>Delivery logs: {overview?.count_sources.delivery_logs}</div>
                {(overview?.unavailable || []).map((item) => (
                  <div key={item}>{item}</div>
                ))}
              </div>
            </SectionCard>
          </>
        )
      ) : null}

      {tab === "executions" ? (
        <SectionCard title="Test execution" subtitle="Each row is one LabOrderTestExecution. Execution status stays separate from report lifecycle and delivery.">
          <div className="flex flex-wrap gap-3 p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order, patient, test, or lab" className="max-w-sm" />
            <select className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All execution statuses</option>
              {["pending", "accepted", "scheduled", "sample_collected", "in_processing", "report_ready", "completed", "cancelled", "rejected", "no_show", "unsupported"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          {executionQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading test executions…</div>
          ) : executionQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load test executions.</div>
          ) : (
            <>
              <ExecutionTable rows={executionQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {executionPages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= executionPages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "reports" ? (
        <SectionCard title="Reports" subtitle="Each row is one active DiagnosticTestReport head. Lifecycle and delivery_status stay separate.">
          <div className="flex flex-wrap gap-3 p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order, report number, patient, or test" className="max-w-sm" />
            <select className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All lifecycle statuses</option>
              {["pending", "in_progress", "ready", "delivered", "rejected"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
            <select className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm" value={deliveryStatus} onChange={(event) => setDeliveryStatus(event.target.value)}>
              <option value="">All report delivery statuses</option>
              {["PENDING", "SENT", "DELIVERED", "VIEWED", "FAILED"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          {reportQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading reports…</div>
          ) : reportQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load reports.</div>
          ) : (
            <>
              <ReportTable rows={reportQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {reportPages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= reportPages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "deliveries" ? (
        <SectionCard title="Report delivery" subtitle="Each row is one LabReportDeliveryLog. Log status stays separate from report lifecycle and report delivery_status.">
          <div className="flex flex-wrap gap-3 p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order, test, or channel" className="max-w-sm" />
            <select className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All delivery log statuses</option>
              {["PENDING", "SENT", "DELIVERED", "VIEWED", "FAILED"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          {deliveryQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading delivery logs…</div>
          ) : deliveryQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load delivery logs.</div>
          ) : (
            <>
              <DeliveryTable rows={deliveryQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {deliveryPages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= deliveryPages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "exceptions" ? (
        <SectionCard title="Exceptions" subtitle="Queues use stored execution, report, artifact, and delivery records only.">
          <div className="flex flex-wrap gap-2 p-4">
            {Object.entries(QUEUE_LABELS).map(([id, label]) => (
              <Button key={id} size="sm" variant={queue === id ? "default" : "outline"} onClick={() => setQueue(id)}>
                {label} ({exceptionsQuery.data?.queues?.[id] ?? 0})
              </Button>
            ))}
          </div>
          {exceptionsQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading exceptions…</div>
          ) : exceptionsQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load exceptions.</div>
          ) : (exceptionsQuery.data?.results || []).length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No records in this queue.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Order</th>
                    <th className="px-4 py-3">Patient</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Detail</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(exceptionsQuery.data?.results || []).map((row, index) => {
                    const item = row as Record<string, unknown>;
                    const href =
                      typeof item.execution_status === "string" && typeof item.id === "string"
                        ? `/super-admin-dashboard/reports/executions/${item.id}/`
                        : typeof item.revision_number === "number" && typeof item.id === "string"
                          ? `/super-admin-dashboard/reports/${item.id}/`
                          : typeof item.report_href === "string"
                            ? item.report_href
                            : typeof item.order_href === "string"
                              ? item.order_href
                              : null;
                    return (
                      <tr key={String(item.id || item.order_id || index)} className="border-t border-[#E5E7EB]">
                        <td className="px-4 py-3">{String(item.order_number || "—")}</td>
                        <td className="px-4 py-3">{String(item.patient_name || "—")}</td>
                        <td className="px-4 py-3">{String(item.execution_status || item.status || item.delivery_status || "—")}</td>
                        <td className="px-4 py-3">
                          {Array.isArray(item.missing_fields) ? item.missing_fields.join(", ") : String(item.reason || item.failure_reason || "—")}
                        </td>
                        <td className="px-4 py-3">
                          {href ? (
                            <Link href={href} className="text-sm font-medium text-[#111827] underline">
                              View
                            </Link>
                          ) : (
                            "—"
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      ) : null}
    </div>
  );
}
