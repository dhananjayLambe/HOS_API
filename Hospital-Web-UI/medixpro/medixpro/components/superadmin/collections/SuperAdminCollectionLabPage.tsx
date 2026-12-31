"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminCollectionLab } from "@/lib/superadmin/collections";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

export function SuperAdminCollectionLabPage({ labId }: { labId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-collection-lab", labId],
    queryFn: () => fetchSuperAdminCollectionLab(labId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Sample Collection" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading lab collection stats…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this laboratory.</div>;

  const lab = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/collections/" className="text-sm text-[#6B7280] hover:underline">
          Back to collections
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{lab.name}</h1>
        <p className="text-sm text-[#6B7280]">Home collections and lab visits for this laboratory.</p>
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        {[
          ["Home collections", lab.home_collections],
          ["Collected", lab.collected],
          ["Lab visits", lab.lab_visits],
          ["No-show", lab.no_show_visits],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{label}</div>
            <div className="mt-1 text-2xl font-semibold">{value}</div>
          </div>
        ))}
      </div>

      <SectionCard title="Branches" subtitle="Counts come from collection requests and visit appointments.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Branch</th>
                <th className="px-4 py-3">Home collections</th>
                <th className="px-4 py-3">Collected</th>
                <th className="px-4 py-3">Visits</th>
                <th className="px-4 py-3">No-show</th>
              </tr>
            </thead>
            <tbody>
              {lab.branches.map((branch) => (
                <tr key={branch.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">
                    {branch.name}
                    <div className="text-xs text-[#6B7280]">{branch.code}</div>
                  </td>
                  <td className="px-4 py-3">{branch.home_collections}</td>
                  <td className="px-4 py-3">{branch.collected}</td>
                  <td className="px-4 py-3">{branch.lab_visits}</td>
                  <td className="px-4 py-3">{branch.no_show_visits}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard title="Home collections" subtitle="Open a collection to see stored timestamps and sample tracking.">
        <div className="space-y-2 p-4 text-sm">
          {lab.home.length === 0 ? (
            <div className="text-[#6B7280]">No home collections for this laboratory.</div>
          ) : (
            lab.home.map((row) => (
              <div key={row.id}>
                <Link href={`/super-admin-dashboard/collections/home/${row.id}/`} className="underline">
                  {row.order_number || row.id}
                </Link>
                <span className="text-[#6B7280]"> · {row.collection_status}</span>
              </div>
            ))
          )}
        </div>
      </SectionCard>

      <SectionCard title="Lab visits" subtitle="Open a visit to see stored timestamps and sample tracking.">
        <div className="space-y-2 p-4 text-sm">
          {lab.visits.length === 0 ? (
            <div className="text-[#6B7280]">No lab visits for this laboratory.</div>
          ) : (
            lab.visits.map((row) => (
              <div key={row.id}>
                <Link href={`/super-admin-dashboard/collections/visits/${row.id}/`} className="underline">
                  {row.order_number || row.id}
                </Link>
                <span className="text-[#6B7280]"> · {row.status}</span>
              </div>
            ))
          )}
        </div>
      </SectionCard>
    </div>
  );
}
