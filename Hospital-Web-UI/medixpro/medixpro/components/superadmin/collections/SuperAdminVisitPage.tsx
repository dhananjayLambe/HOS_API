"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminLabVisit } from "@/lib/superadmin/collections";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

function display(value: string | null | undefined) {
  return value || "—";
}

export function SuperAdminVisitPage({ visitId }: { visitId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-lab-visit", visitId],
    queryFn: () => fetchSuperAdminLabVisit(visitId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Sample Collection" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading lab visit…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this lab visit.</div>;

  const row = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/collections/" className="text-sm text-[#6B7280] hover:underline">
          Back to collections
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{display(row.order_number)}</h1>
        <p className="text-sm text-[#6B7280]">
          {display(row.patient_name)} · {display(row.patient_phone)} · {row.status}
        </p>
      </div>

      <SectionCard title="Lab visit" subtitle="Stored visit fields only. Missing values stay Not recorded.">
        <div className="grid gap-3 p-4 md:grid-cols-2 text-sm">
          <div>Lab: {display(row.lab_name)} / {row.branch_name}</div>
          <div>Appointment: {display(row.appointment_date)} {row.appointment_slot}</div>
          <div>Confirmed at: {row.confirmed_at}</div>
          <div>Checked in at: {row.checked_in_at}</div>
          <div>Completed at: {row.completed_at}</div>
          <div>No-show at: {row.no_show_at}</div>
          <div>No-show reason: {row.no_show_reason}</div>
          <div>Cancelled at: {row.cancelled_at}</div>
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

      <SectionCard title="Samples" subtitle="Barcode, receipt, and rejection come from LabSampleTracking. Check-in time is not lab receipt.">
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
