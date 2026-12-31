"use client";

import {
  labCardSurface,
  labKpiLabel,
  labKpiValue,
  labPageTitle,
  labSectionTitle,
  labStatusCardShell,
  labTextMuted,
} from "@/components/labs/labDesignTokens";
import { fetchSuperAdminOverview } from "@/lib/superadmin/api";
import type { SuperAdminPlaceholderMetric } from "@/lib/superadmin/types";
import { cn } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

function placeholderValue(metric: SuperAdminPlaceholderMetric): string {
  if (metric.status === "not_connected" || metric.value == null) return "—";
  return String(metric.value);
}

function metricStatusLabel(metric: SuperAdminPlaceholderMetric): string {
  return metric.status === "not_connected" ? "Not connected" : "Connected";
}

export function SuperAdminOverview() {
  const query = useQuery({
    queryKey: ["super-admin-overview"],
    queryFn: fetchSuperAdminOverview,
  });

  if (query.isPending) {
    return <div className="text-sm text-[#6B7280]">Loading overview…</div>;
  }

  if (query.isError || !query.data) {
    return <div className="text-sm text-destructive">Overview is unavailable.</div>;
  }

  const data = query.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className={labPageTitle}>Overview Dashboard</h1>
        <p className={cn(labTextMuted, "mt-1 text-sm")}>
          Platform health and pending work. Live counts connect when each module is verified.
        </p>
      </div>

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {data.metrics.map((metric) => (
          <div key={metric.key} className={labStatusCardShell}>
            <p className={labKpiLabel}>{metric.label}</p>
            <p className={cn(labKpiValue, "mt-3")}>{placeholderValue(metric)}</p>
            <p className={cn(labTextMuted, "mt-2 text-xs")}>{metricStatusLabel(metric)}</p>
          </div>
        ))}
      </div>

      <section className={cn(labCardSurface, "overflow-hidden")}>
        <div className="border-b border-[#ECEBFF] px-5 py-4">
          <h2 className={labSectionTitle}>Pending action queue</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-[#F4F1FF] text-xs uppercase tracking-wide text-[#6B7280]">
              <tr>
                <th className="px-5 py-3 font-semibold">Queue</th>
                <th className="px-5 py-3 font-semibold">Count</th>
                <th className="px-5 py-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.queues.map((queue) => (
                <tr key={queue.key} className="border-t border-[#ECEBFF]">
                  <td className="px-5 py-3">
                    {queue.href ? (
                      <Link href={queue.href} className="font-medium text-[#6D4FF5] hover:underline">
                        {queue.label}
                      </Link>
                    ) : (
                      queue.label
                    )}
                  </td>
                  <td className="px-5 py-3 tabular-nums">{placeholderValue(queue)}</td>
                  <td className="px-5 py-3 text-[#6B7280]">{metricStatusLabel(queue)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className={cn(labCardSurface, "p-5")}>
        <h2 className={labSectionTitle}>Diagnostic order lifecycle</h2>
        <ol className="mt-4 grid gap-3 md:grid-cols-2">
          {data.lifecycle.map((step) => (
            <li key={step.key} className="rounded-xl border border-[#ECEBFF] bg-[#F4F1FF]/50 px-4 py-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-[#6D4FF5]">Step {step.step}</p>
              <p className="mt-1 text-sm text-[#111827]">{step.label}</p>
            </li>
          ))}
        </ol>
      </section>

      <div className="grid gap-4 xl:grid-cols-2">
        <section className={cn(labCardSurface, "p-5")}>
          <h2 className={labSectionTitle}>Performance</h2>
          <ul className="mt-4 space-y-3">
            {data.performance.map((item) => (
              <li key={item.key} className="flex items-center justify-between gap-3 text-sm">
                {item.href ? (
                  <Link href={item.href} className="text-[#6D4FF5] hover:underline">
                    {item.label}
                  </Link>
                ) : (
                  <span>{item.label}</span>
                )}
                <span className="tabular-nums text-[#6B7280]">{placeholderValue(item)}</span>
              </li>
            ))}
          </ul>
        </section>
        <section className={cn(labCardSurface, "p-5")}>
          <h2 className={labSectionTitle}>Revenue</h2>
          <ul className="mt-4 space-y-3">
            {data.revenue.map((item) => (
              <li key={item.key} className="flex items-center justify-between gap-3 text-sm">
                <span>{item.label}</span>
                <span className="tabular-nums text-[#6B7280]">{placeholderValue(item)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
