"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import {
  fetchDoctorPerformanceDoctors,
  fetchDoctorPerformanceFilters,
  fetchDoctorPerformanceOverview,
  fetchDoctorPerformanceTrends,
} from "@/lib/superadmin/doctorPerformance";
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

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

function conversionLabel(value: number | null | undefined) {
  if (value === null || value === undefined) return "—";
  return `${value}%`;
}

function rupeeLabel(value: string | number | null | undefined) {
  const amount = Number(value ?? 0);
  return `₹${amount.toFixed(2)}`;
}

export function SuperAdminDoctorPerformancePage() {
  const [period, setPeriod] = useState("this_month");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [doctorId, setDoctorId] = useState("");
  const [clinicId, setClinicId] = useState("");
  const [specialty, setSpecialty] = useState("");
  const [page, setPage] = useState(1);
  const [definitionsOpen, setDefinitionsOpen] = useState(false);

  const params = useMemo(
    () => ({
      period,
      date_from: period === "custom" ? dateFrom || undefined : undefined,
      date_to: period === "custom" ? dateTo || undefined : undefined,
      doctor_id: doctorId || undefined,
      clinic_id: clinicId || undefined,
      specialty: specialty || undefined,
    }),
    [period, dateFrom, dateTo, doctorId, clinicId, specialty],
  );

  const filtersQuery = useQuery({
    queryKey: ["super-admin-doctor-performance-filters"],
    queryFn: fetchDoctorPerformanceFilters,
    retry: false,
  });
  const overviewQuery = useQuery({
    queryKey: ["super-admin-doctor-performance-overview", params],
    queryFn: () => fetchDoctorPerformanceOverview(params),
    retry: false,
  });
  const trendsQuery = useQuery({
    queryKey: ["super-admin-doctor-performance-trends", params],
    queryFn: () => fetchDoctorPerformanceTrends(params),
    retry: false,
  });
  const doctorsQuery = useQuery({
    queryKey: ["super-admin-doctor-performance-doctors", params, page],
    queryFn: () => fetchDoctorPerformanceDoctors({ ...params, page, page_size: 20 }),
    placeholderData: keepPreviousData,
    retry: false,
  });

  if ([filtersQuery.error, overviewQuery.error, trendsQuery.error, doctorsQuery.error].some(isForbidden)) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Doctor Performance" />;
  }

  const overview = overviewQuery.data;
  const pages = Math.max(1, Math.ceil((doctorsQuery.data?.count || 0) / 20));
  const definitions = overview?.metric_definitions || {};

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-[#111827]">Doctor Performance</h1>
          <p className="text-sm text-[#6B7280]">
            Read-only EMR and diagnostic activity. Super Admin observes. Doctor workflows stay unchanged.
          </p>
          <p className="mt-1 text-sm font-medium text-[#111827]">{overview?.period.label || "Loading selected period…"}</p>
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

      <div className="flex flex-wrap gap-2">
        {PERIODS.map((item) => (
          <Button
            key={item.id}
            size="sm"
            variant={period === item.id ? "default" : "outline"}
            onClick={() => {
              setPeriod(item.id);
              setPage(1);
            }}
          >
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

      <div className="flex flex-wrap gap-2">
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={doctorId}
          onChange={(event) => {
            setDoctorId(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All doctors</option>
          {(filtersQuery.data?.doctors || []).map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={clinicId}
          onChange={(event) => {
            setClinicId(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All clinics</option>
          {(filtersQuery.data?.clinics || []).map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <select
          className="rounded-md border border-[#E5E7EB] px-3 py-2 text-sm"
          value={specialty}
          onChange={(event) => {
            setSpecialty(event.target.value);
            setPage(1);
          }}
        >
          <option value="">All specialties</option>
          {(filtersQuery.data?.specialties || []).map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>

      {overviewQuery.isPending ? (
        <div className="text-sm text-[#6B7280]">Loading doctor performance…</div>
      ) : overviewQuery.isError ? (
        <div className="text-sm text-red-600">Unable to load doctor performance.</div>
      ) : overview ? (
        <>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {[
              { label: "Completed OPD consultations", value: overview.kpis.completed_consultations },
              { label: "Diagnostic tests prescribed", value: overview.kpis.tests_prescribed },
              { label: "Diagnostic orders generated", value: overview.kpis.orders_generated },
              { label: "Medicines prescribed", value: overview.kpis.medicines_prescribed },
              { label: "Tests completed by labs", value: overview.kpis.tests_completed },
              { label: "Ordered selling value", value: rupeeLabel(overview.kpis.ordered_selling_value) },
            ].map((card) => (
              <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
                <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
              </div>
            ))}
          </div>

          <SectionCard title="Consultation trend" subtitle="Completed consultations, prescribed tests, generated orders, and medicines by day.">
            {trendsQuery.isPending ? (
              <div className="p-4 text-sm text-[#6B7280]">Loading trends…</div>
            ) : trendsQuery.isError ? (
              <div className="p-4 text-sm text-red-600">Unable to load trends.</div>
            ) : (
              <div className="h-72 p-4">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trendsQuery.data?.results || []}>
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
            )}
          </SectionCard>

          <div className="grid gap-4 xl:grid-cols-2">
            <SectionCard title="Diagnostic conversion" subtitle="Catalog and package investigations convert at investigation grain. Test lines stay separate.">
              <div className="grid gap-3 p-4 sm:grid-cols-2">
                <div>Tests prescribed: {overview.diagnostics.tests_prescribed}</div>
                <div>Catalog advised: {overview.diagnostics.catalog_advised}</div>
                <div>Packages advised: {overview.diagnostics.packages_advised}</div>
                <div>Custom advised: {overview.diagnostics.custom_advised}</div>
                <div>Orders generated: {overview.diagnostics.orders_generated}</div>
                <div>Individual test lines: {overview.diagnostics.test_lines}</div>
                <div>Tests completed by labs: {overview.diagnostics.tests_completed}</div>
                <div>
                  Conversion: {conversionLabel(overview.diagnostics.conversion)} ({overview.diagnostics.conversion_numerator}/
                  {overview.diagnostics.conversion_denominator})
                </div>
                <div>Unlinked eligible items: {overview.diagnostics.unlinked_eligible}</div>
                <div>Ordered selling value: {rupeeLabel(overview.diagnostics.ordered_selling_value)}</div>
                <div>Completed selling value: {rupeeLabel(overview.diagnostics.completed_selling_value)}</div>
                <div>Doctor earning: {rupeeLabel(overview.diagnostics.doctor_earning)}</div>
                <div>Lab payout: {rupeeLabel(overview.diagnostics.lab_payout)}</div>
                <div>Platform earning: {rupeeLabel(overview.diagnostics.platform_earning)}</div>
                <div>Completed doctor earning: {rupeeLabel(overview.diagnostics.completed_doctor_earning)}</div>
                <div>Completed lab payout: {rupeeLabel(overview.diagnostics.completed_lab_payout)}</div>
                <div>Completed platform earning: {rupeeLabel(overview.diagnostics.completed_platform_earning)}</div>
              </div>
            </SectionCard>
            <SectionCard title="Medicine activity" subtitle="Finalized active prescriptions and non-deleted medicine lines.">
              <div className="grid gap-3 p-4 sm:grid-cols-2">
                <div>Prescriptions: {overview.medicines.prescriptions}</div>
                <div>Medicine items: {overview.medicines.medicine_items}</div>
                <div>Consultations with medicines: {overview.medicines.consultations_with_medicines}</div>
                <div>Cancelled visits: {overview.consultations.cancelled}</div>
                <div>No-show visits: {overview.consultations.no_show}</div>
                <div>Unattributed consultations: {overview.consultations.unattributed}</div>
              </div>
            </SectionCard>
          </div>

          <SectionCard title="Adoption" subtitle="Doctors with a completed encounter in the selected period. Login frequency is not recorded.">
            <div className="grid gap-3 p-4 sm:grid-cols-3">
              <div>Doctors with activity: {overview.adoption.doctors_with_activity}</div>
              <div>Walk-in: {overview.consultations.visit_types.walk_in}</div>
              <div>Follow-up: {overview.consultations.visit_types.follow_up}</div>
              <div>Scheduled: {overview.consultations.visit_types.scheduled}</div>
              <div>Login frequency: {overview.adoption.login_frequency}</div>
            </div>
          </SectionCard>
        </>
      ) : null}

      <SectionCard title="Doctor-wise performance" subtitle="A doctor is not inactive only because few tests were prescribed.">
        {doctorsQuery.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading doctors…</div>
        ) : doctorsQuery.isError ? (
          <div className="p-4 text-sm text-red-600">Unable to load doctor rows.</div>
        ) : (doctorsQuery.data?.results || []).length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No doctor activity matches this view.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Doctor</th>
                    <th className="px-4 py-3">Consultations</th>
                    <th className="px-4 py-3">Tests advised</th>
                    <th className="px-4 py-3">Tests completed</th>
                    <th className="px-4 py-3">Orders generated</th>
                    <th className="px-4 py-3">Medicines</th>
                    <th className="px-4 py-3">Conversion</th>
                    <th className="px-4 py-3">Ordered value</th>
                    <th className="px-4 py-3">Completed value</th>
                    <th className="px-4 py-3">Doctor earning</th>
                    <th className="px-4 py-3">Active days</th>
                    <th className="px-4 py-3">Last activity</th>
                  </tr>
                </thead>
                <tbody>
                  {(doctorsQuery.data?.results || []).map((row) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link href={row.href} className="font-medium text-[#111827] underline">
                          {row.name}
                        </Link>
                        <div className="text-xs text-[#6B7280]">{row.specialty}</div>
                      </td>
                      <td className="px-4 py-3">{row.consultations}</td>
                      <td className="px-4 py-3">{row.tests_advised}</td>
                      <td className="px-4 py-3">{row.tests_completed}</td>
                      <td className="px-4 py-3">{row.orders_generated}</td>
                      <td className="px-4 py-3">{row.medicines}</td>
                      <td className="px-4 py-3">{conversionLabel(row.conversion)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.ordered_selling_value)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.completed_selling_value)}</td>
                      <td className="px-4 py-3">{rupeeLabel(row.doctor_earning)}</td>
                      <td className="px-4 py-3">{row.active_days}</td>
                      <td className="px-4 py-3">{row.last_activity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between p-4 text-sm">
              <span>
                Page {page} of {pages}
              </span>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>
                  Previous
                </Button>
                <Button size="sm" variant="outline" disabled={page >= pages} onClick={() => setPage((value) => value + 1)}>
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </SectionCard>
    </div>
  );
}
