"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminRoutingRun } from "@/lib/superadmin/assignments";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

function formatWhen(value: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export function SuperAdminRoutingRunPage({ runId }: { runId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-routing-run", runId],
    queryFn: () => fetchSuperAdminRoutingRun(runId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab Assignments and Routing" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading routing run…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this routing run.</div>;

  const run = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/assignments/" className="text-sm text-[#6B7280] hover:underline">
          Back to routing
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{run.order_number || "Routing run"}</h1>
        <p className="text-sm text-[#6B7280]">
          {run.patient_name || "Unknown patient"} · {run.patient_phone || "—"} · {run.routing_status}
        </p>
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">Historical pincode</div>
          <div className="mt-1 text-lg font-semibold">{run.resolved_pincode || "unknown"}</div>
          <div className="text-xs text-[#6B7280]">{run.resolved_location_source || "—"}</div>
        </div>
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">Routing winner</div>
          <div className="mt-1 text-lg font-semibold">{run.winner?.lab_name || "None"}</div>
          <div className="text-xs text-[#6B7280]">{run.winner?.branch_name || "—"}</div>
        </div>
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">Lab acceptance</div>
          <div className="mt-1 text-lg font-semibold">{run.lab_assignment?.status || "—"}</div>
          <div className="text-xs text-[#6B7280]">{run.lab_assignment?.rejection_reason || "Separate from routing winner"}</div>
        </div>
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">Collection</div>
          <div className="mt-1 text-lg font-semibold">{run.requested_collection_mode || "—"}</div>
          <div className="text-xs text-[#6B7280]">{formatWhen(run.started_at)}</div>
        </div>
      </div>

      {run.order_href ? (
        <Link href={run.order_href} className="text-sm font-medium underline">
          Open order tracking
        </Link>
      ) : null}

      {run.routing_status === "no_match_found" ? (
        <SectionCard title="Why no lab was selected" subtitle="Reasons come from the stored routing run. Eligibility is not recomputed.">
          <div className="space-y-2 p-4 text-sm">
            <div>Reason status: {run.reason_status}</div>
            <div>Evaluated branches: {run.evaluated_branch_count ?? "—"}</div>
            <div>Rejected branches: {run.rejected_branch_count ?? "—"}</div>
            <div>Stored reject samples: {run.reject_snapshots_persisted ?? run.rejected_labs.length}</div>
            {run.reject_samples_capped ? <div>Reject samples are capped. The histogram still covers every rejected branch.</div> : null}
            {(run.no_match_reasons || []).map((reason) => (
              <div key={reason.code}>
                {reason.label} ({reason.count})
              </div>
            ))}
          </div>
        </SectionCard>
      ) : null}

      {run.routing_status === "failed" ? (
        <SectionCard title="Routing failure" subtitle="The stored error text is shown as recorded.">
          <div className="p-4 text-sm">{run.error_message || "reason not recorded"}</div>
        </SectionCard>
      ) : null}

      <SectionCard title="Ranked eligible labs" subtitle="Successful runs store ranked eligible branches and decision scores.">
        {run.eligible_labs.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No eligible lab snapshots were stored for this run.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Rank</th>
                  <th className="px-4 py-3">Lab / branch</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">TAT</th>
                  <th className="px-4 py-3">Distance</th>
                  <th className="px-4 py-3">Final score</th>
                  <th className="px-4 py-3">Coverage</th>
                </tr>
              </thead>
              <tbody>
                {run.eligible_labs.map((row) => (
                  <tr key={row.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">{row.ranking_position ?? "—"}</td>
                    <td className="px-4 py-3">
                      {row.lab_name}
                      <div className="text-xs text-[#6B7280]">{row.branch_name}</div>
                    </td>
                    <td className="px-4 py-3">{row.estimated_price || "—"}</td>
                    <td className="px-4 py-3">{row.estimated_tat_hours ?? "—"}</td>
                    <td className="px-4 py-3">{row.distance_km || "—"}</td>
                    <td className="px-4 py-3">{row.decision?.final_score || "—"}</td>
                    <td className="px-4 py-3">{row.coverage.coverage_type}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      <SectionCard title="Rejected branches" subtitle="Ineligible samples are stored on no-match runs. Successful runs currently keep ranked eligible branches only.">
        {run.rejected_labs.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">
            {run.routing_status === "completed"
              ? "Rejected branches were not stored for this successful run."
              : "No rejected branch samples were stored."}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Lab / branch</th>
                  <th className="px-4 py-3">Reasons</th>
                  <th className="px-4 py-3">Missing tests</th>
                  <th className="px-4 py-3">Coverage</th>
                </tr>
              </thead>
              <tbody>
                {run.rejected_labs.map((row) => (
                  <tr key={row.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">
                      {row.lab_name}
                      <div className="text-xs text-[#6B7280]">{row.branch_name}</div>
                    </td>
                    <td className="px-4 py-3">{row.ineligibility_reasons.map((item) => item.label).join("; ") || "—"}</td>
                    <td className="px-4 py-3">{row.missing_tests.map((item) => item.name || item.service_id).join(", ") || "—"}</td>
                    <td className="px-4 py-3">{row.coverage.coverage_type}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      <SectionCard title="Routing events" subtitle="Events are the stored routing audit trail. Routing completed is not lab acceptance.">
        <div className="space-y-2 p-4 text-sm">
          {run.events.map((event) => (
            <div key={event.id}>
              {event.event_type} · {formatWhen(event.created_at)}
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}
