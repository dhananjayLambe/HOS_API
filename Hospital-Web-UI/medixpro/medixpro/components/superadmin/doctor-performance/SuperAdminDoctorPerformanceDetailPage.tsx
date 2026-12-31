"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { fetchDoctorPerformanceDoctor } from "@/lib/superadmin/doctorPerformance";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import { Info } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip as ChartTooltip, XAxis, YAxis } from "recharts";

const PERIODS = [
  { id: "today", label: "Today" },
  { id: "yesterday", label: "Yesterday" },
  { id: "last_7_days", label: "Last 7 days" },
  { id: "last_30_days", label: "Last 30 days" },
  { id: "this_month", label: "This month" },
  { id: "previous_month", label: "Previous month" },
  { id: "custom", label: "Custom" },
];

function conversionLabel(value: number | null | undefined) {
  if (value === null || value === undefined) return "—";
  return `${value}%`;
}

function rupeeLabel(value: string | number | null | undefined) {
  const amount = Number(value ?? 0);
  return `₹${amount.toFixed(2)}`;
}

export function SuperAdminDoctorPerformanceDetailPage({ doctorId }: { doctorId: string }) {
  const [period, setPeriod] = useState("this_month");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [definitionsOpen, setDefinitionsOpen] = useState(false);
  const params = useMemo(
    () => ({
      period,
      date_from: period === "custom" ? dateFrom || undefined : undefined,
      date_to: period === "custom" ? dateTo || undefined : undefined,
    }),
    [period, dateFrom, dateTo],
  );
  const query = useQuery({
    queryKey: ["super-admin-doctor-performance-detail", doctorId, params],
    queryFn: () => fetchDoctorPerformanceDoctor(doctorId, params),
    placeholderData: keepPreviousData,
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Doctor Performance" />;
  }
  if (query.isPending && !query.data) return <div className="text-sm text-[#6B7280]">Loading doctor activity…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load this doctor.</div>;

  const row = query.data;
  const definitions = row.metric_definitions || {};

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/doctor-performance/" className="text-sm text-[#6B7280] hover:underline">
          Back to doctor performance
        </Link>
        <div className="mt-2 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold text-[#111827]">{row.doctor?.name || "Doctor"}</h1>
            <p className="text-sm text-[#6B7280]">
              {row.doctor?.specialty} · {row.doctor?.application_status}
            </p>
            <p className="mt-1 text-sm font-medium text-[#111827]">{row.period.label}</p>
          </div>
          <TooltipProvider delayDuration={0}>
            <Tooltip open={definitionsOpen} onOpenChange={setDefinitionsOpen}>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  className="inline-flex items-center gap-1 rounded-md border border-[#E5E7EB] px-3 py-2 text-sm text-[#374151]"
                  aria-label="Metric definitions"
                  onClick={() => setDefinitionsOpen((value) => !value)}
                >
                  <Info className="h-4 w-4" />
                  Metric definitions
                </button>
              </TooltipTrigger>
              <TooltipContent className="max-w-md space-y-2 p-3 text-xs leading-5">
                <p>{definitions.completed_consultations}</p>
                <p>{definitions.tests_prescribed}</p>
                <p>{definitions.orders_generated}</p>
                <p>{definitions.test_lines}</p>
                <p>{definitions.tests_completed}</p>
                <p>{definitions.conversion}</p>
                <p>{definitions.rupees}</p>
                <p>{definitions.medicines}</p>
                <p>{definitions.active_days}</p>
                <p>{definitions.last_activity}</p>
                <p>Prescribed investigations, generated orders, expanded test lines, and lab-completed test lines are different counts.</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {PERIODS.map((item) => (
          <Button key={item.id} size="sm" variant={period === item.id ? "default" : "outline"} onClick={() => setPeriod(item.id)}>
            {item.label}
          </Button>
        ))}
      </div>

      {period === "custom" ? (
        <div className="flex flex-wrap gap-2">
          <Input type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} className="max-w-[180px]" />
          <Input type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} className="max-w-[180px]" />
        </div>
      ) : null}

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {[
          { label: "Completed OPD consultations", value: row.kpis.completed_consultations },
          { label: "Diagnostic tests prescribed", value: row.kpis.tests_prescribed },
          { label: "Diagnostic orders generated", value: row.kpis.orders_generated },
          { label: "Medicines prescribed", value: row.kpis.medicines_prescribed },
          { label: "Tests completed by labs", value: row.kpis.tests_completed },
          { label: "Ordered selling value", value: rupeeLabel(row.kpis.ordered_selling_value) },
        ].map((card) => (
          <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
            <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
            <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
          </div>
        ))}
      </div>

      <SectionCard title="Activity trend" subtitle="Daily completed consultations, prescribed tests, generated orders, and medicines.">
        <div className="h-72 p-4">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={row.trends || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis allowDecimals={false} />
              <ChartTooltip />
              <Legend />
              <Line type="monotone" dataKey="completed_consultations" name="Consultations" stroke="#111827" dot={false} />
              <Line type="monotone" dataKey="tests_prescribed" name="Tests prescribed" stroke="#2563EB" dot={false} />
              <Line type="monotone" dataKey="orders_generated" name="Orders generated" stroke="#059669" dot={false} />
              <Line type="monotone" dataKey="medicines_prescribed" name="Medicines" stroke="#D97706" dot={false} />
              <Line type="monotone" dataKey="tests_completed" name="Tests completed" stroke="#7C3AED" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      <div className="grid gap-4 xl:grid-cols-2">
        <SectionCard title="Consultation breakdown" subtitle="Visit type, cancelled, and no-show counts for this doctor.">
          <div className="grid gap-3 p-4 sm:grid-cols-2">
            <div>Walk-in: {row.consultations.visit_types.walk_in}</div>
            <div>Follow-up: {row.consultations.visit_types.follow_up}</div>
            <div>Scheduled: {row.consultations.visit_types.scheduled}</div>
            <div>Cancelled: {row.consultations.cancelled}</div>
            <div>No-show: {row.consultations.no_show}</div>
          </div>
        </SectionCard>
        <SectionCard title="Diagnostic conversion" subtitle="Prescribed investigations, generated orders, and test lines stay separate.">
          <div className="grid gap-3 p-4 sm:grid-cols-2">
            <div>Catalog advised: {row.diagnostics.catalog_advised}</div>
            <div>Packages advised: {row.diagnostics.packages_advised}</div>
            <div>Custom advised: {row.diagnostics.custom_advised}</div>
            <div>Orders generated: {row.diagnostics.orders_generated}</div>
            <div>Individual test lines: {row.diagnostics.test_lines}</div>
            <div>Tests completed by labs: {row.diagnostics.tests_completed}</div>
            <div>
              Conversion: {conversionLabel(row.diagnostics.conversion)} ({row.diagnostics.conversion_numerator}/
              {row.diagnostics.conversion_denominator})
            </div>
            <div>Ordered selling value: {rupeeLabel(row.diagnostics.ordered_selling_value)}</div>
            <div>Completed selling value: {rupeeLabel(row.diagnostics.completed_selling_value)}</div>
            <div>Doctor earning: {rupeeLabel(row.diagnostics.doctor_earning)}</div>
            <div>Lab payout: {rupeeLabel(row.diagnostics.lab_payout)}</div>
            <div>Platform earning: {rupeeLabel(row.diagnostics.platform_earning)}</div>
            <div>Completed doctor earning: {rupeeLabel(row.diagnostics.completed_doctor_earning)}</div>
            <div>Completed lab payout: {rupeeLabel(row.diagnostics.completed_lab_payout)}</div>
            <div>Completed platform earning: {rupeeLabel(row.diagnostics.completed_platform_earning)}</div>
          </div>
        </SectionCard>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <SectionCard title="Medicine activity" subtitle="Finalized prescriptions and non-deleted medicine lines.">
          <div className="grid gap-3 p-4 sm:grid-cols-2">
            <div>Prescriptions: {row.medicines.prescriptions}</div>
            <div>Medicine items: {row.medicines.medicine_items}</div>
            <div>Consultations with medicines: {row.medicines.consultations_with_medicines}</div>
          </div>
        </SectionCard>
        <SectionCard title="Adoption" subtitle="Active days and last activity use Django TIME_ZONE. Login frequency is not recorded.">
          <div className="grid gap-3 p-4 sm:grid-cols-2">
            <div>Active days: {row.adoption.active_days ?? 0}</div>
            <div>Last activity: {row.adoption.last_activity || "Not recorded"}</div>
            <div>Login frequency: {row.adoption.login_frequency}</div>
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
