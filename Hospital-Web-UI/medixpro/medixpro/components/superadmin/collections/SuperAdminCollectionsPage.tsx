"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminCollectionExceptions,
  fetchSuperAdminCollectionLabs,
  fetchSuperAdminCollectionOverview,
  fetchSuperAdminCollectionSamples,
  fetchSuperAdminHomeCollections,
  fetchSuperAdminLabVisits,
  type SuperAdminHomeCollectionRow,
  type SuperAdminSampleRow,
  type SuperAdminVisitRow,
} from "@/lib/superadmin/collections";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

type CollectionTab = "overview" | "home" | "visits" | "samples" | "labs" | "exceptions";

const TABS: Array<{ id: CollectionTab; label: string }> = [
  { id: "overview", label: "Overview" },
  { id: "home", label: "Home Collection" },
  { id: "visits", label: "Lab Visits" },
  { id: "samples", label: "Sample Tracking" },
  { id: "labs", label: "Lab Performance" },
  { id: "exceptions", label: "Exceptions" },
];

const QUEUE_LABELS: Record<string, string> = {
  pending_collection: "Pending collection",
  failed_collection: "Failed collection",
  delayed_collection: "Delayed collection",
  delayed_visit: "Delayed visit",
  no_show: "No-show",
  missing_updates: "Missing updates",
  sample_not_recorded: "Sample not recorded",
};

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

function display(value: string | null | undefined) {
  return value || "—";
}

function HomeTable({ rows }: { rows: SuperAdminHomeCollectionRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No home collections match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Lab</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Slot</th>
            <th className="px-4 py-3">Phlebotomist</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{display(row.order_number)}</div>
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
                <div className="text-xs text-[#6B7280]">{row.branch_name}</div>
              </td>
              <td className="px-4 py-3">{row.collection_status}</td>
              <td className="px-4 py-3">
                <div>{display(row.preferred_date)}</div>
                <div className="text-xs text-[#6B7280]">{row.preferred_slot}</div>
              </td>
              <td className="px-4 py-3">{row.phlebotomist}</td>
              <td className="px-4 py-3">
                <Link href={`/super-admin-dashboard/collections/home/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
                  View collection
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function VisitTable({ rows }: { rows: SuperAdminVisitRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No lab visits match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Patient</th>
            <th className="px-4 py-3">Lab</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Appointment</th>
            <th className="px-4 py-3">Action</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{display(row.order_number)}</div>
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
                <div className="text-xs text-[#6B7280]">{row.branch_name}</div>
              </td>
              <td className="px-4 py-3">{row.status}</td>
              <td className="px-4 py-3">
                <div>{display(row.appointment_date)}</div>
                <div className="text-xs text-[#6B7280]">{row.appointment_slot}</div>
              </td>
              <td className="px-4 py-3">
                <Link href={`/super-admin-dashboard/collections/visits/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
                  View visit
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SampleTable({ rows }: { rows: SuperAdminSampleRow[] }) {
  if (rows.length === 0) {
    return <div className="p-4 text-sm text-[#6B7280]">No sample rows match this view.</div>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
          <tr>
            <th className="px-4 py-3">Order</th>
            <th className="px-4 py-3">Test</th>
            <th className="px-4 py-3">Barcode</th>
            <th className="px-4 py-3">Sample status</th>
            <th className="px-4 py-3">Lab receipt</th>
            <th className="px-4 py-3">Rejection</th>
            <th className="px-4 py-3">Execution</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.order_id || "order"}-${row.test_line_id}`} className="border-t border-[#E5E7EB]">
              <td className="px-4 py-3">
                <div className="font-medium text-[#111827]">{display(row.order_number)}</div>
                <div className="text-xs text-[#6B7280]">{display(row.patient_name)}</div>
              </td>
              <td className="px-4 py-3">{display(row.test_name)}</td>
              <td className="px-4 py-3">{row.sample_barcode}</td>
              <td className="px-4 py-3">{row.sample_status}</td>
              <td className="px-4 py-3">{row.received_at_lab}</td>
              <td className="px-4 py-3">{row.rejected_reason}</td>
              <td className="px-4 py-3">{row.execution_status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SuperAdminCollectionsPage() {
  const [tab, setTab] = useState<CollectionTab>("overview");
  const [period, setPeriod] = useState("all");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [queue, setQueue] = useState("pending_collection");

  const periodParam = period === "all" ? undefined : period;
  const overviewQuery = useQuery({
    queryKey: ["super-admin-collection-overview", period],
    queryFn: () => fetchSuperAdminCollectionOverview({ period: periodParam }),
    retry: false,
  });
  const homeQuery = useQuery({
    queryKey: ["super-admin-collection-home", search, period, status, page],
    queryFn: () =>
      fetchSuperAdminHomeCollections({
        search: search || undefined,
        period: periodParam,
        status: status || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "home",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const visitQuery = useQuery({
    queryKey: ["super-admin-collection-visits", search, period, status, page],
    queryFn: () =>
      fetchSuperAdminLabVisits({
        search: search || undefined,
        period: periodParam,
        status: status || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "visits",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const sampleQuery = useQuery({
    queryKey: ["super-admin-collection-samples", search, page],
    queryFn: () => fetchSuperAdminCollectionSamples({ search: search || undefined, page, page_size: 20 }),
    enabled: tab === "samples",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const labsQuery = useQuery({
    queryKey: ["super-admin-collection-labs", period],
    queryFn: () => fetchSuperAdminCollectionLabs({ period: periodParam, page_size: 50 }),
    enabled: tab === "labs",
    retry: false,
  });
  const exceptionsQuery = useQuery({
    queryKey: ["super-admin-collection-exceptions", queue, period],
    queryFn: () => fetchSuperAdminCollectionExceptions({ queue, period: periodParam, page_size: 50 }),
    enabled: tab === "exceptions",
    retry: false,
  });

  const overview = overviewQuery.data;
  const countCards = useMemo(
    () => [
      { label: "Home collections", value: overview?.home_collections ?? 0 },
      { label: "Lab visits", value: overview?.lab_visits ?? 0 },
      { label: "Pending collections", value: overview?.pending_collections ?? 0 },
      { label: "Collected", value: overview?.collected ?? 0 },
      { label: "Failed collections", value: overview?.failed_collections ?? 0 },
      { label: "Checked in", value: overview?.checked_in_visits ?? 0 },
      { label: "No-show", value: overview?.no_show_visits ?? 0 },
      { label: "Sample tracking recorded", value: overview?.sample_tracking_recorded ?? 0 },
    ],
    [overview],
  );

  if (overviewQuery.isError && isForbidden(overviewQuery.error)) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Sample Collection" />;
  }

  const homePages = Math.max(1, Math.ceil((homeQuery.data?.count ?? 0) / 20));
  const visitPages = Math.max(1, Math.ceil((visitQuery.data?.count ?? 0) / 20));
  const samplePages = Math.max(1, Math.ceil((sampleQuery.data?.count ?? 0) / 20));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Sample Collection</h1>
        <p className="text-sm text-[#6B7280]">
          Read-only monitoring of home collections, lab visits, and sample tracking. Lab Admin continues to operate these workflows.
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
          <div className="text-sm text-[#6B7280]">Loading collection overview…</div>
        ) : overviewQuery.isError ? (
          <div className="text-sm text-red-600">Unable to load collection overview.</div>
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
              subtitle={`Home collections use ${overview?.date_fields.home_collections}. Lab visits use ${overview?.date_fields.lab_visits}.`}
            >
              <div className="space-y-2 p-4 text-sm text-[#374151]">
                <div>Home collections: {overview?.count_sources.home_collections}</div>
                <div>Lab visits: {overview?.count_sources.lab_visits}</div>
                <div>Sample tracking: {overview?.count_sources.sample_tracking_recorded}</div>
                {(overview?.unavailable || []).map((item) => (
                  <div key={item}>{item}</div>
                ))}
              </div>
            </SectionCard>
          </>
        )
      ) : null}

      {tab === "home" ? (
        <SectionCard title="Home collection" subtitle="Each row is one LabCollectionRequest. Counts do not use home-mode orders.">
          <div className="flex flex-wrap gap-3 p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order, patient, or lab" className="max-w-sm" />
            <select className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All collection statuses</option>
              {["PENDING", "ASSIGNED", "IN_PROGRESS", "COLLECTED", "FAILED", "CANCELLED"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          {homeQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading home collections…</div>
          ) : homeQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load home collections.</div>
          ) : (
            <>
              <HomeTable rows={homeQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {homePages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= homePages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "visits" ? (
        <SectionCard title="Lab visits" subtitle="Each row is one LabVisitAppointment.">
          <div className="flex flex-wrap gap-3 p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order, patient, or lab" className="max-w-sm" />
            <select className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All visit statuses</option>
              {["PENDING", "CONFIRMED", "CHECKED_IN", "COMPLETED", "NO_SHOW", "CANCELLED", "RESCHEDULED"].map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
          {visitQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading lab visits…</div>
          ) : visitQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load lab visits.</div>
          ) : (
            <>
              <VisitTable rows={visitQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {visitPages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= visitPages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "samples" ? (
        <SectionCard title="Sample tracking" subtitle="Barcode, receipt, and rejection stay Not recorded until a LabSampleTracking row exists.">
          <div className="p-4">
            <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search order or patient" className="max-w-sm" />
          </div>
          {sampleQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading sample tracking…</div>
          ) : sampleQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load sample tracking.</div>
          ) : (
            <>
              <SampleTable rows={sampleQuery.data?.results || []} />
              <div className="flex items-center justify-between p-4 text-sm">
                <span>
                  Page {page} of {samplePages}
                </span>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                    Previous
                  </Button>
                  <Button size="sm" variant="outline" disabled={page >= samplePages} onClick={() => setPage((value) => value + 1)}>
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </SectionCard>
      ) : null}

      {tab === "labs" ? (
        <SectionCard title="Lab and branch performance" subtitle="Counts come from collection requests and visit appointments.">
          {labsQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading lab performance…</div>
          ) : labsQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load lab performance.</div>
          ) : (labsQuery.data?.results || []).length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No collection activity in this period.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Lab</th>
                    <th className="px-4 py-3">Home collections</th>
                    <th className="px-4 py-3">Collected</th>
                    <th className="px-4 py-3">Failed</th>
                    <th className="px-4 py-3">Visits</th>
                    <th className="px-4 py-3">Checked in</th>
                    <th className="px-4 py-3">No-show</th>
                    <th className="px-4 py-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {(labsQuery.data?.results || []).map((row) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">{row.name}</td>
                      <td className="px-4 py-3">{row.home_collections}</td>
                      <td className="px-4 py-3">{row.collected}</td>
                      <td className="px-4 py-3">{row.failed_collections}</td>
                      <td className="px-4 py-3">{row.lab_visits}</td>
                      <td className="px-4 py-3">{row.checked_in_visits}</td>
                      <td className="px-4 py-3">{row.no_show_visits}</td>
                      <td className="px-4 py-3">
                        <Link href={`/super-admin-dashboard/collections/labs/${row.id}/`} className="text-sm font-medium text-[#111827] underline">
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
        <SectionCard title="Exceptions" subtitle="Pending, failed, delayed, and missing updates use stored dates and timestamps.">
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
                      typeof item.id === "string" && "collection_status" in item
                        ? `/super-admin-dashboard/collections/home/${item.id}/`
                        : typeof item.id === "string"
                          ? `/super-admin-dashboard/collections/visits/${item.id}/`
                          : typeof item.order_href === "string"
                            ? item.order_href
                            : null;
                    return (
                      <tr key={String(item.id || item.order_id || index)} className="border-t border-[#E5E7EB]">
                        <td className="px-4 py-3">{String(item.order_number || "—")}</td>
                        <td className="px-4 py-3">{String(item.patient_name || "—")}</td>
                        <td className="px-4 py-3">{String(item.collection_status || item.status || "—")}</td>
                        <td className="px-4 py-3">
                          {Array.isArray(item.missing_fields) ? item.missing_fields.join(", ") : String(item.reason || item.failure_reason || item.no_show_reason || "—")}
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
