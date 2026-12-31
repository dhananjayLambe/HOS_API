"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminHomeCollection } from "@/lib/superadmin/collections";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

function display(value: string | null | undefined) {
  return value || "—";
}

export function SuperAdminHomeCollectionPage({ collectionId }: { collectionId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-home-collection", collectionId],
    queryFn: () => fetchSuperAdminHomeCollection(collectionId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Sample Collection" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading home collection…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this home collection.</div>;

  const row = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/collections/" className="text-sm text-[#6B7280] hover:underline">
          Back to collections
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{display(row.order_number)}</h1>
        <p className="text-sm text-[#6B7280]">
          {display(row.patient_name)} · {display(row.patient_phone)} · {row.collection_status}
        </p>
      </div>

      <SectionCard title="Home collection" subtitle="Stored collection fields only. Missing values stay Not recorded.">
        <div className="grid gap-3 p-4 md:grid-cols-2 text-sm">
          <div>Lab: {display(row.lab_name)} / {row.branch_name}</div>
          <div>Preferred slot: {display(row.preferred_date)} {row.preferred_slot}</div>
          <div>Confirmed date: {row.confirmed_date}</div>
          <div>Confirmed slot: {row.confirmed_slot}</div>
          <div>Phlebotomist: {row.phlebotomist}</div>
          <div>Assigned at: {row.assigned_at}</div>
          <div>In progress at: {row.in_progress_at}</div>
          <div>Collected at: {row.collected_at}</div>
          <div>Failed at: {row.failed_at}</div>
          <div>Failure reason: {row.failure_reason}</div>
          <div>Assignment: {display(row.assignment_status)}</div>
          {row.order_href ? (
            <div>
              <Link href={row.order_href} className="underline">
                Open order tracking
              </Link>
            </div>
          ) : null}
        </div>
      </SectionCard>

      <SectionCard title="Samples" subtitle="Barcode, receipt, and rejection come from LabSampleTracking. Collection collected_at is not lab receipt.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Test</th>
                <th className="px-4 py-3">Barcode</th>
                <th className="px-4 py-3">Sample status</th>
                <th className="px-4 py-3">Lab receipt</th>
                <th className="px-4 py-3">Rejection</th>
                <th className="px-4 py-3">Execution</th>
              </tr>
            </thead>
            <tbody>
              {row.samples.map((sample) => (
                <tr key={sample.test_line_id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">{display(sample.test_name)}</td>
                  <td className="px-4 py-3">{sample.sample_barcode}</td>
                  <td className="px-4 py-3">{sample.sample_status}</td>
                  <td className="px-4 py-3">{sample.received_at_lab}</td>
                  <td className="px-4 py-3">{sample.rejected_reason}</td>
                  <td className="px-4 py-3">{sample.execution_status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
