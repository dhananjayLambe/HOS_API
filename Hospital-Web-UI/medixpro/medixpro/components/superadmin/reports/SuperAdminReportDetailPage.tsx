"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminReport } from "@/lib/superadmin/reports";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

function display(value: string | null | undefined) {
  return value || "—";
}

export function SuperAdminReportDetailPage({ reportId }: { reportId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-report", reportId],
    queryFn: () => fetchSuperAdminReport(reportId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Test Execution and Reports" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading report…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this report.</div>;

  const row = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/reports/" className="text-sm text-[#6B7280] hover:underline">
          Back to reports
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{display(row.order_number)}</h1>
        <p className="text-sm text-[#6B7280]">
          {display(row.patient_name)} · {display(row.patient_phone)} · {row.status} · {row.delivery_status}
        </p>
      </div>

      <SectionCard title="Report" subtitle="Lifecycle, delivery_status, and delivery-log status stay separate. Clinical contents are not shown.">
        <div className="grid gap-3 p-4 md:grid-cols-2 text-sm">
          <div>Test: {display(row.test_name)}</div>
          <div>Lab: {row.lab_name} / {row.branch_name}</div>
          <div>Report number: {row.report_number}</div>
          <div>Lifecycle: {row.status}</div>
          <div>Delivery status: {row.delivery_status}</div>
          <div>Revision: {row.revision_number}</div>
          <div>Reupload reason: {row.last_reupload_reason}</div>
          <div>Ready at: {row.ready_at}</div>
          <div>Delivered at: {row.delivered_at}</div>
          <div>Primary file: {row.has_usable_primary_artifact ? row.primary_artifact_filename : "Not recorded"}</div>
          <div>Primary type: {row.primary_artifact_type}</div>
          <div>Primary uploaded at: {row.primary_artifact_uploaded_at}</div>
          <div>Execution status: {row.execution_status}</div>
          {row.order_href ? (
            <div>
              <Link href={row.order_href} className="underline">
                Open order tracking
              </Link>
            </div>
          ) : null}
          {row.execution_href ? (
            <div>
              <Link href={row.execution_href} className="underline">
                Open execution
              </Link>
            </div>
          ) : null}
        </div>
      </SectionCard>

      <SectionCard title="Revisions" subtitle="Superseded revisions stay listed for audit. The list page shows the active head only.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Revision</th>
                <th className="px-4 py-3">Lifecycle</th>
                <th className="px-4 py-3">Delivery status</th>
                <th className="px-4 py-3">Created</th>
              </tr>
            </thead>
            <tbody>
              {row.revisions.map((item) => (
                <tr key={item.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">{item.revision_number}</td>
                  <td className="px-4 py-3">{item.status}</td>
                  <td className="px-4 py-3">{item.delivery_status}</td>
                  <td className="px-4 py-3">{display(item.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard title="Delivery logs" subtitle="Recipient is masked. Log status is not inferred from report delivered.">
        {row.deliveries.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No delivery logs recorded.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Channel</th>
                  <th className="px-4 py-3">Log status</th>
                  <th className="px-4 py-3">Recipient</th>
                  <th className="px-4 py-3">Sent</th>
                  <th className="px-4 py-3">Delivered</th>
                  <th className="px-4 py-3">Failure</th>
                </tr>
              </thead>
              <tbody>
                {row.deliveries.map((item) => (
                  <tr key={item.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">{item.delivery_channel}</td>
                    <td className="px-4 py-3">{item.delivery_status}</td>
                    <td className="px-4 py-3">{item.recipient}</td>
                    <td className="px-4 py-3">{item.sent_at}</td>
                    <td className="px-4 py-3">{item.delivered_at}</td>
                    <td className="px-4 py-3">{item.failure_reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>
    </div>
  );
}
