"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminRoutingPincode } from "@/lib/superadmin/assignments";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

export function SuperAdminRoutingPincodePage({ code }: { code: string }) {
  const query = useQuery({
    queryKey: ["super-admin-routing-pincode", code],
    queryFn: () => fetchSuperAdminRoutingPincode(code),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab Assignments and Routing" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading pincode coverage…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this pincode.</div>;

  const detail = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/assignments/" className="text-sm text-[#6B7280] hover:underline">
          Back to routing
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">Pincode {detail.pincode}</h1>
        <p className="text-sm text-[#6B7280]">
          {detail.city || "Unknown city"}
          {detail.state ? `, ${detail.state}` : ""} · {detail.place_source || "place source unknown"}
        </p>
        <p className="text-sm text-[#6B7280]">{detail.coverage_note}</p>
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        {[
          ["Requests", detail.routing_requests],
          ["Assigned", detail.assigned],
          ["No match", detail.no_match_found],
          ["Failed", detail.failed],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{label}</div>
            <div className="mt-1 text-2xl font-semibold">{value}</div>
          </div>
        ))}
      </div>

      <SectionCard title="Why routing found no lab" subtitle="Histogram uses stored no-match summaries for this historical pincode.">
        {(detail.no_match_reason_histogram || []).length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No stored no-match reasons for this pincode.</div>
        ) : (
          <div className="space-y-2 p-4 text-sm">
            {detail.no_match_reason_histogram.map((row) => (
              <div key={row.code}>
                {row.label}: {row.count}
              </div>
            ))}
          </div>
        )}
      </SectionCard>

      <SectionCard title="Explicit service-area coverage" subtitle="These branches list this pincode on BranchServiceArea.">
        <div className="space-y-2 p-4 text-sm">
          {detail.explicit_coverage.length === 0 ? <div>No explicit coverage rows for this pincode.</div> : null}
          {detail.explicit_coverage.map((row) => (
            <div key={row.branch_id}>
              {row.lab_name} · {row.branch_name}
            </div>
          ))}
        </div>
      </SectionCard>

      <SectionCard title="Default-allow branches" subtitle="Branches with zero service-area rows are default-allow. This is not explicit pincode coverage.">
        <div className="space-y-2 p-4 text-sm">
          {detail.default_allow_branches.length === 0 ? <div>No default-allow branches.</div> : null}
          {detail.default_allow_branches.map((row) => (
            <div key={row.branch_id}>
              {row.lab_name} · {row.branch_name}
            </div>
          ))}
        </div>
      </SectionCard>

      <SectionCard title="Historical snapshot appearances" subtitle="These counts come from stored routing snapshots for runs that resolved to this pincode.">
        <div className="space-y-2 p-4 text-sm">
          {detail.historical_snapshots.map((row) => (
            <div key={`${row.lab_name}-${row.branch_name}`}>
              {row.lab_name} · {row.branch_name}: {row.appearances} appearances, {row.eligible_appearances} eligible, {row.rejected_appearances} rejected samples
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}
