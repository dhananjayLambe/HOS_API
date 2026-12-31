"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminOrderLab } from "@/lib/superadmin/orders";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

export function SuperAdminOrderLabPage({ labId }: { labId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-order-lab", labId],
    queryFn: () => fetchSuperAdminOrderLab(labId, { page_size: 50 }),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Orders" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading laboratory orders…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load laboratory orders.</div>;

  const lab = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/orders/" className="text-sm text-[#6B7280] hover:underline">
          Back to orders
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{lab.name}</h1>
        <p className="text-sm text-[#6B7280]">Laboratory order monitoring. Phone {lab.phone || "—"}.</p>
      </div>
      <div className="grid gap-3 md:grid-cols-4">
        {[
          ["Total", lab.total],
          ["Pending acceptance", lab.pending_acceptance],
          ["Processing", lab.processing],
          ["Completed", lab.completed],
        ].map(([label, value]) => (
          <div key={String(label)} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{label}</div>
            <div className="mt-1 text-2xl font-semibold">{value}</div>
          </div>
        ))}
      </div>
      <SectionCard title="Branches" subtitle="Order counts by branch.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Branch</th>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Total</th>
                <th className="px-4 py-3">Completed</th>
                <th className="px-4 py-3">Pending</th>
              </tr>
            </thead>
            <tbody>
              {lab.branches.map((branch) => (
                <tr key={branch.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">{branch.name}</td>
                  <td className="px-4 py-3">{branch.code}</td>
                  <td className="px-4 py-3">{branch.total}</td>
                  <td className="px-4 py-3">{branch.completed}</td>
                  <td className="px-4 py-3">{branch.pending}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
      <SectionCard title="Orders" subtitle="Open tracking for any order assigned to this laboratory.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Patient</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Report</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody>
              {lab.orders.map((order) => (
                <tr key={order.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">{order.order_number}</td>
                  <td className="px-4 py-3">{order.patient_name || "—"}</td>
                  <td className="px-4 py-3">{order.order_status}</td>
                  <td className="px-4 py-3">{order.report_status}</td>
                  <td className="px-4 py-3">
                    <Link href={`/super-admin-dashboard/orders/${order.id}/`} className="underline">
                      View order tracking
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
