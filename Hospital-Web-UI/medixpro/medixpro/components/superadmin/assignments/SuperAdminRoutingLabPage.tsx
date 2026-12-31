"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminRoutingLab } from "@/lib/superadmin/assignments";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

export function SuperAdminRoutingLabPage({ labId }: { labId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-routing-lab", labId],
    queryFn: () => fetchSuperAdminRoutingLab(labId, { page_size: 50 }),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab Assignments and Routing" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading lab routing stats…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this laboratory.</div>;

  const lab = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/assignments/" className="text-sm text-[#6B7280] hover:underline">
          Back to routing
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{lab.name}</h1>
        <p className="text-sm text-[#6B7280]">Selected counts use routing winners. Accepted and rejected counts use lab assignment status.</p>
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        {[
          ["Considered", lab.considered],
          ["Selected", lab.selected],
          ["Lab accepted", lab.lab_accepted],
          ["Lab rejected", lab.lab_rejected],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{label}</div>
            <div className="mt-1 text-2xl font-semibold">{value}</div>
          </div>
        ))}
      </div>

      <SectionCard title="Branches" subtitle="Considered counts come from stored routing snapshots.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Branch</th>
                <th className="px-4 py-3">Considered</th>
                <th className="px-4 py-3">Eligible</th>
                <th className="px-4 py-3">Rejected samples</th>
                <th className="px-4 py-3">Selected</th>
              </tr>
            </thead>
            <tbody>
              {lab.branches.map((branch) => (
                <tr key={branch.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">
                    {branch.name}
                    <div className="text-xs text-[#6B7280]">{branch.code}</div>
                  </td>
                  <td className="px-4 py-3">{branch.considered}</td>
                  <td className="px-4 py-3">{branch.eligible}</td>
                  <td className="px-4 py-3">{branch.rejected_samples}</td>
                  <td className="px-4 py-3">{branch.selected}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard title="Selected routing runs" subtitle="Open a run to see ranking, scores, and lab acceptance.">
        <div className="space-y-2 p-4 text-sm">
          {lab.runs.map((run) => (
            <div key={run.id}>
              <Link href={`/super-admin-dashboard/assignments/runs/${run.id}/`} className="underline">
                {run.order_number}
              </Link>{" "}
              · {run.lab_assignment_status || "—"} · {run.resolved_pincode || "unknown"}
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}
