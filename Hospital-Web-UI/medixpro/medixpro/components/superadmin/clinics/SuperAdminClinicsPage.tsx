"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { ClinicReviewActions } from "@/components/superadmin/clinics/ClinicReviewActions";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminClinics,
  type ClinicListView,
  type SuperAdminClinicRow,
} from "@/lib/superadmin/clinics";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

const VIEWS: Array<{ id: ClinicListView; label: string }> = [
  { id: "all", label: "All Clinics" },
  { id: "pending", label: "Pending" },
  { id: "approved", label: "Approved" },
  { id: "rejected", label: "Rejected" },
  { id: "inactive", label: "Inactive Access" },
  { id: "active", label: "Active Access" },
];

export function SuperAdminClinicsPage() {
  const [view, setView] = useState<ClinicListView>("all");
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [pincode, setPincode] = useState("");
  const [page, setPage] = useState(1);
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["super-admin-clinics", view, search, city, pincode, page],
    queryFn: () =>
      fetchSuperAdminClinics({
        view,
        search: search || undefined,
        city: city || undefined,
        pincode: pincode || undefined,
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
      { label: "Total", value: counts?.total ?? 0, view: "all" as ClinicListView },
      { label: "Pending", value: counts?.pending ?? 0, view: "pending" as ClinicListView },
      { label: "Approved", value: counts?.approved ?? 0, view: "approved" as ClinicListView },
      { label: "Rejected", value: counts?.rejected ?? 0, view: "rejected" as ClinicListView },
    ],
    [counts],
  );

  const selectView = (nextView: ClinicListView) => {
    setView(nextView);
    setPage(1);
  };

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Clinic" />;
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Clinic</h1>
        <p className="text-sm text-[#6B7280]">Review clinic registrations, approval status, and platform access.</p>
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

      <SectionCard title="Clinic list" subtitle="Search by clinic name, city, or pincode.">
        <div className="grid gap-3 p-4 md:grid-cols-3">
          <Input placeholder="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
          <Input placeholder="City" value={city} onChange={(e) => setCity(e.target.value)} />
          <Input placeholder="Pincode" value={pincode} onChange={(e) => setPincode(e.target.value)} />
        </div>
        {query.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading clinics…</div>
        ) : query.isError ? (
          <div className="p-4 text-sm text-red-600">Unable to load clinics.</div>
        ) : rows.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No clinics match this view.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Clinic</th>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Pincode</th>
                  <th className="px-4 py-3">Contact</th>
                  <th className="px-4 py-3">Registered</th>
                  <th className="px-4 py-3">Approval</th>
                  <th className="px-4 py-3">Access</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row: SuperAdminClinicRow) => (
                  <tr key={row.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">
                      <Link
                        className="font-medium text-[#111827] hover:underline"
                        href={`/super-admin-dashboard/clinics/${row.id}/`}
                      >
                        {row.name}
                      </Link>
                      <div className="text-xs text-[#6B7280]">{row.admin_name || "No clinic admin"}</div>
                    </td>
                    <td className="px-4 py-3">{row.code || "—"}</td>
                    <td className="px-4 py-3">{row.city || "—"}</td>
                    <td className="px-4 py-3">{row.pincode || "—"}</td>
                    <td className="px-4 py-3">{row.primary_contact}</td>
                    <td className="px-4 py-3">{row.registered_at ? row.registered_at.slice(0, 10) : "—"}</td>
                    <td className="px-4 py-3">{row.status}</td>
                    <td className="px-4 py-3">{row.access_status}</td>
                    <td className="px-4 py-3">
                      <ClinicReviewActions
                        clinicId={row.id}
                        approvalStatus={row.status}
                        accessStatus={row.access_status}
                        compact
                        onChanged={() => queryClient.invalidateQueries({ queryKey: ["super-admin-clinics"] })}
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
    </div>
  );
}
