"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { fetchSuperAdminDoctorAcquisitionDetail, type SuperAdminPatientRow } from "@/lib/superadmin/patients";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useState } from "react";

export function SuperAdminDoctorAcquisitionPage({ doctorId }: { doctorId: string }) {
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["super-admin-patient-doctor", doctorId, page],
    queryFn: () => fetchSuperAdminDoctorAcquisitionDetail(doctorId, { page, page_size: 20 }),
    retry: false,
    placeholderData: keepPreviousData,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Patient" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading doctor acquisition…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load doctor acquisition.</div>;

  const doctor = query.data;
  const totalPages = Math.max(1, Math.ceil((doctor.count ?? 0) / 20));

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/patients/" className="text-sm text-[#6B7280] hover:underline">
          Back to patients
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{doctor.name}</h1>
        <p className="text-sm text-[#6B7280]">
          {doctor.specialty} · {doctor.clinic_affiliation} · {doctor.city || "No city"} · {doctor.total_added} accounts
        </p>
      </div>

      <SectionCard title="Patients attributed to this doctor" subtitle="Original creator stays fixed after later consultations.">
        {doctor.patients.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No patient accounts attributed to this doctor.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Patient</th>
                  <th className="px-4 py-3">Patient ID</th>
                  <th className="px-4 py-3">Mobile</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Registered</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody>
                {doctor.patients.map((row: SuperAdminPatientRow) => (
                  <tr key={row.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">
                      <Link className="font-medium text-[#111827] hover:underline" href={`/super-admin-dashboard/patients/${row.id}/`}>
                        {row.name || "Unnamed patient"}
                      </Link>
                    </td>
                    <td className="px-4 py-3">{row.public_id || "—"}</td>
                    <td className="px-4 py-3">{row.mobile || "—"}</td>
                    <td className="px-4 py-3">{row.city || "—"}</td>
                    <td className="px-4 py-3">{row.created_at ? row.created_at.slice(0, 10) : "—"}</td>
                    <td className="px-4 py-3">{row.is_active ? "Active" : "Inactive"}</td>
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
