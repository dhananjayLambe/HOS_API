"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminExecution } from "@/lib/superadmin/reports";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

function display(value: string | null | undefined) {
  return value || "—";
}

export function SuperAdminExecutionPage({ executionId }: { executionId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-execution", executionId],
    queryFn: () => fetchSuperAdminExecution(executionId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Test Execution and Reports" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading test execution…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this test execution.</div>;

  const row = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/reports/" className="text-sm text-[#6B7280] hover:underline">
          Back to reports
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{display(row.order_number)}</h1>
        <p className="text-sm text-[#6B7280]">
          {display(row.patient_name)} · {display(row.patient_phone)} · {row.execution_status}
        </p>
      </div>

      <SectionCard title="Test execution" subtitle="Stored execution fields only. Missing timestamps stay Not recorded.">
        <div className="grid gap-3 p-4 md:grid-cols-2 text-sm">
          <div>Test: {display(row.test_name)}</div>
          <div>Lab: {display(row.lab_name)} / {display(row.branch_name)}</div>
          <div>Execution status: {row.execution_status}</div>
          <div>Execution type: {row.execution_type}</div>
          <div>Report lifecycle: {row.report_status}</div>
          <div>Report delivery status: {row.report_delivery_status}</div>
          <div>Assignment: {display(row.assignment_status)}</div>
          <div>Source: {row.execution_source}</div>
          <div>Provisioned at: {row.provisioned_at}</div>
          {row.order_href ? (
            <div>
              <Link href={row.order_href} className="underline">
                Open order tracking
              </Link>
            </div>
          ) : null}
          {row.report_href ? (
            <div>
              <Link href={row.report_href} className="underline">
                Open active report
              </Link>
            </div>
          ) : null}
        </div>
      </SectionCard>

      <SectionCard title="Stored timestamps" subtitle="There is no execution history table. Empty lifecycle timestamps stay Not recorded.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Field</th>
                <th className="px-4 py-3">Value</th>
              </tr>
            </thead>
            <tbody>
              {row.history.map((item) => (
                <tr key={item.label} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">{item.label}</td>
                  <td className="px-4 py-3">{item.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
