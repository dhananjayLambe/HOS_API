"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { fetchSuperAdminOrder } from "@/lib/superadmin/orders";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

function formatWhen(value: unknown) {
  if (!value || typeof value !== "string") return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

export function SuperAdminOrderDetailPage({ orderId }: { orderId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-order", orderId],
    queryFn: () => fetchSuperAdminOrder(orderId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Orders" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading order tracking…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this order.</div>;

  const order = query.data;
  const collection = order.collection || {};

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/orders/" className="text-sm text-[#6B7280] hover:underline">
          Back to orders
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{order.order_number}</h1>
        <p className="text-sm text-[#6B7280]">{order.support_sentence}</p>
      </div>

      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          variant="outline"
          onClick={() => {
            void navigator.clipboard.writeText(order.order_number);
          }}
        >
          Copy order number
        </Button>
        {order.call_href ? (
          <a href={order.call_href}>
            <Button size="sm" variant="outline">
              Call patient
            </Button>
          </a>
        ) : null}
        {order.lab_contact?.href ? (
          <Link href={order.lab_contact.href}>
            <Button size="sm" variant="outline">
              Open lab details
            </Button>
          </Link>
        ) : null}
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        {[
          ["Patient", `${order.patient_name || "—"} · ${order.mobile || "—"}`],
          ["Doctor / clinic", `${order.doctor_name || "—"} · ${order.clinic_name || "—"}`],
          ["Lab / branch", `${order.lab_name || "Unassigned"} · ${order.branch_name || "—"}`],
          ["Order value", order.final_amount],
        ].map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{label}</div>
            <div className="mt-1 text-sm font-semibold text-[#111827]">{value}</div>
          </div>
        ))}
      </div>

      <div className="grid gap-3 md:grid-cols-5">
        {[
          ["Order status", order.order_status],
          ["Routing", order.routing_status],
          ["Lab acceptance", order.assignment_status || "—"],
          ["Collection", order.collection_status || "—"],
          ["Report", order.report_status],
        ].map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{label}</div>
            <div className="mt-1 text-sm font-semibold text-[#111827]">{value}</div>
          </div>
        ))}
      </div>

      <SectionCard title="Timeline" subtitle="Only recorded timestamps are shown.">
        {order.timeline.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No timeline events recorded yet.</div>
        ) : (
          <ol className="space-y-3 p-4">
            {order.timeline.map((event) => (
              <li key={`${event.key}-${event.at}`} className="border-l-2 border-[#E5E7EB] pl-3">
                <div className="font-medium text-[#111827]">{event.label}</div>
                <div className="text-xs text-[#6B7280]">
                  {formatWhen(event.at)}
                  {event.actor ? ` · ${event.actor}` : ""}
                </div>
                {event.detail ? <div className="text-sm text-[#374151]">{event.detail}</div> : null}
              </li>
            ))}
          </ol>
        )}
      </SectionCard>

      <SectionCard title="Test-wise status" subtitle="Execution and report delivery stay separate for each test.">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Test</th>
                <th className="px-4 py-3">Execution</th>
                <th className="px-4 py-3">Report</th>
                <th className="px-4 py-3">Delivery</th>
                <th className="px-4 py-3">Ready</th>
                <th className="px-4 py-3">Delivered</th>
              </tr>
            </thead>
            <tbody>
              {order.tests.map((test) => (
                <tr key={test.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">{test.name || "—"}</td>
                  <td className="px-4 py-3">{test.execution_status || test.line_status}</td>
                  <td className="px-4 py-3">{test.report_status}</td>
                  <td className="px-4 py-3">{test.delivery_status || "—"}</td>
                  <td className="px-4 py-3">{formatWhen(test.ready_at)}</td>
                  <td className="px-4 py-3">{formatWhen(test.delivered_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      <SectionCard title="Collection or visit" subtitle="Home collection and lab visit details from the assigned workflow.">
        <div className="grid gap-3 p-4 md:grid-cols-2 text-sm">
          <div>Mode: {String(collection.mode || order.collection_mode || "—")}</div>
          <div>Status: {String(collection.status || "—")}</div>
          <div>Collected / checked in: {formatWhen(collection.collected_at || collection.checked_in_at)}</div>
          <div>Confirmed: {formatWhen(collection.confirmed_at || collection.confirmed_date)}</div>
          {collection.address ? <div className="md:col-span-2">Address: {JSON.stringify(collection.address)}</div> : null}
          {collection.failure_reason ? <div className="md:col-span-2">Failure: {String(collection.failure_reason)}</div> : null}
        </div>
      </SectionCard>

      <SectionCard title="Lab contact" subtitle="Use these details when the laboratory must confirm the current status.">
        <div className="space-y-1 p-4 text-sm">
          <div>{order.lab_contact?.lab_name || "No laboratory assigned"}</div>
          <div>Phone: {order.lab_contact?.lab_phone || "—"}</div>
          <div>
            Branch: {order.lab_contact?.branch_name || "—"} {order.lab_contact?.branch_code ? `(${order.lab_contact.branch_code})` : ""}
          </div>
          {order.lab_contact?.address ? (
            <div>
              {order.lab_contact.address.address_line_1}, {order.lab_contact.address.city} {order.lab_contact.address.pincode}
            </div>
          ) : null}
        </div>
      </SectionCard>

      <SectionCard title="Report delivery" subtitle="Sent is not the same as delivered.">
        {order.communications.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No report delivery events recorded.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Channel</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Sent</th>
                  <th className="px-4 py-3">Delivered</th>
                  <th className="px-4 py-3">Viewed</th>
                </tr>
              </thead>
              <tbody>
                {order.communications.map((row, index) => (
                  <tr key={`${row.channel}-${index}`} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">{row.channel}</td>
                    <td className="px-4 py-3">{row.status}</td>
                    <td className="px-4 py-3">{formatWhen(row.sent_at)}</td>
                    <td className="px-4 py-3">{formatWhen(row.delivered_at)}</td>
                    <td className="px-4 py-3">{formatWhen(row.viewed_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      {order.exceptions.length > 0 ? (
        <SectionCard title="Exceptions" subtitle="Recorded rejection, cancellation, routing, or delivery failures.">
          <ul className="space-y-2 p-4 text-sm">
            {order.exceptions.map((item, index) => (
              <li key={`${item.type}-${index}`}>
                {item.type}: {item.reason || "No reason recorded"}
              </li>
            ))}
          </ul>
        </SectionCard>
      ) : null}
    </div>
  );
}
