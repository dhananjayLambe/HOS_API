"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { DoctorReviewActions } from "@/components/superadmin/doctors/DoctorReviewActions";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminDoctors,
  type DoctorListView,
  type SuperAdminDoctorRow,
} from "@/lib/superadmin/doctors";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

const VIEWS: Array<{ id: DoctorListView; label: string }> = [
  { id: "all", label: "All Doctors" },
  { id: "onboarding", label: "Onboarding Applications" },
  { id: "kyc", label: "KYC & Document Verification" },
  { id: "pending", label: "Pending Reviews" },
  { id: "approved", label: "Approved Doctors" },
  { id: "rejected", label: "Rejected Applications" },
  { id: "suspended", label: "Suspended / Deactivated" },
];

export function SuperAdminDoctorsPage() {
  const [view, setView] = useState<DoctorListView>("all");
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [pincode, setPincode] = useState("");
  const [specialty, setSpecialty] = useState("");
  const [page, setPage] = useState(1);
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["super-admin-doctors", view, search, city, pincode, specialty, page],
    queryFn: () =>
      fetchSuperAdminDoctors({
        view,
        search: search || undefined,
        city: city || undefined,
        pincode: pincode || undefined,
        specialty: specialty || undefined,
        page,
        page_size: 20,
      }),
    retry: false,
    placeholderData: keepPreviousData,
  });

  const counts = query.data?.counts;
  const rows = query.data?.results ?? [];
  const totalPages = Math.max(1, Math.ceil((query.data?.count ?? 0) / 20));

  const countCards = useMemo(
    () => [
      { label: "Total", value: counts?.total ?? 0, view: "all" as DoctorListView },
      { label: "Pending", value: counts?.pending ?? 0, view: "pending" as DoctorListView },
      { label: "Approved", value: counts?.approved ?? 0, view: "approved" as DoctorListView },
      { label: "Rejected", value: counts?.rejected ?? 0, view: "rejected" as DoctorListView },
    ],
    [counts],
  );

  const selectView = (nextView: DoctorListView) => {
    setView(nextView);
    setPage(1);
  };

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Doctor" />;
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Doctor</h1>
        <p className="text-sm text-[#6B7280]">Review onboarding applications, KYC documents, and live doctor counts.</p>
      </div>

      <div className="grid gap-3 md:grid-cols-4">
        {countCards.map((card) => {
          const selected = view === card.view;
          return (
            <button
              key={card.label}
              type="button"
              onClick={() => selectView(card.view)}
              className={`rounded-2xl border p-4 text-left transition ${
                selected
                  ? "border-[#111827] bg-[#111827] text-white"
                  : "border-[#E5E7EB] bg-white hover:border-[#111827]"
              }`}
            >
              <div className={`text-xs uppercase tracking-wide ${selected ? "text-white/80" : "text-[#6B7280]"}`}>
                {card.label}
              </div>
              <div className={`mt-1 text-2xl font-semibold ${selected ? "text-white" : "text-[#111827]"}`}>{card.value}</div>
            </button>
          );
        })}
      </div>

      <div className="flex flex-wrap gap-2">
        {VIEWS.map((item) => (
          <Button
            key={item.id}
            variant={view === item.id ? "default" : "outline"}
            size="sm"
            onClick={() => selectView(item.id)}
          >
            {item.label}
          </Button>
        ))}
      </div>

      <SectionCard title="Doctor list" subtitle="Search by name, mobile, application reference, or registration number.">
        <div className="grid gap-3 p-4 md:grid-cols-4">
          <Input placeholder="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
          <Input placeholder="City" value={city} onChange={(e) => setCity(e.target.value)} />
          <Input placeholder="Pincode" value={pincode} onChange={(e) => setPincode(e.target.value)} />
          <Input placeholder="Specialty" value={specialty} onChange={(e) => setSpecialty(e.target.value)} />
        </div>
        {query.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading doctors…</div>
        ) : query.isError ? (
          <div className="p-4 text-sm text-red-600">Unable to load doctors.</div>
        ) : rows.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No doctors match this view.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Doctor</th>
                  <th className="px-4 py-3">Reference</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Specialty</th>
                  <th className="px-4 py-3">Application</th>
                  <th className="px-4 py-3">KYC</th>
                  <th className="px-4 py-3">Documents</th>
                  <th className="px-4 py-3">Access</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row: SuperAdminDoctorRow) => (
                  <tr key={row.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">
                      <Link className="font-medium text-[#111827] hover:underline" href={`/super-admin-dashboard/doctors/${row.id}/`}>
                        {row.name || row.mobile}
                      </Link>
                      <div className="text-xs text-[#6B7280]">{row.mobile}</div>
                      {row.duplicate_warning ? <div className="text-xs text-amber-700">Duplicate warning</div> : null}
                      {row.sla_overdue ? <div className="text-xs text-red-600">SLA overdue</div> : null}
                    </td>
                    <td className="px-4 py-3">{row.application_reference}</td>
                    <td className="px-4 py-3">{row.city || "—"}</td>
                    <td className="px-4 py-3">{row.specialty}</td>
                    <td className="px-4 py-3">{row.application_status}</td>
                    <td className="px-4 py-3">{row.kyc_overall_status}</td>
                    <td className="px-4 py-3">
                      <div>
                        {(row.uploaded_documents ?? []).length
                          ? (row.uploaded_documents ?? [])
                              .filter((item) => item.is_current !== false)
                              .map((item) => item.label)
                              .join(", ")
                          : "No documents uploaded"}
                      </div>
                      <Link
                        className="text-xs text-[#111827] hover:underline"
                        href={`/super-admin-dashboard/doctors/${row.id}/#documents`}
                      >
                        View documents
                      </Link>
                    </td>
                    <td className="px-4 py-3">{row.account_access_status}</td>
                    <td className="px-4 py-3">
                      <DoctorReviewActions
                        doctorId={row.id}
                        applicationStatus={row.application_status}
                        accountAccessStatus={row.account_access_status}
                        compact
                        onChanged={() => queryClient.invalidateQueries({ queryKey: ["super-admin-doctors"] })}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="flex items-center justify-between p-4">
          <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
            Previous
          </Button>
          <span className="text-sm text-[#6B7280]">
            Page {page} of {totalPages}
          </span>
          <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => setPage((value) => value + 1)}>
            Next
          </Button>
        </div>
      </SectionCard>

      {counts ? (
        <div className="grid gap-4 md:grid-cols-3">
          <CountMap title="Doctors by city" values={counts.by_city} />
          <CountMap title="Doctors by pincode" values={counts.by_pincode} />
          <CountMap title="Doctors by specialty" values={counts.by_specialty} />
        </div>
      ) : null}
    </div>
  );
}

function CountMap({ title, values }: { title: string; values: Record<string, number> }) {
  const entries = Object.entries(values);
  return (
    <SectionCard title={title}>
      <div className="space-y-2 p-4 text-sm">
        {entries.length === 0 ? <div className="text-[#6B7280]">No data</div> : null}
        {entries.map(([key, value]) => (
          <div key={key} className="flex justify-between">
            <span>{key}</span>
            <span className="font-medium">{value}</span>
          </div>
        ))}
      </div>
    </SectionCard>
  );
}
