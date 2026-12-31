"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { fetchSuperAdminPatient } from "@/lib/superadmin/patients";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";

export function SuperAdminPatientDetailPage({ accountId }: { accountId: string }) {
  const query = useQuery({
    queryKey: ["super-admin-patient", accountId],
    queryFn: () => fetchSuperAdminPatient(accountId),
    retry: false,
  });

  if (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Patient" />;
  }
  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading patient…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load patient.</div>;

  const patient = query.data;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/super-admin-dashboard/patients/" className="text-sm text-[#6B7280] hover:underline">
          Back to patients
        </Link>
        <h1 className="text-2xl font-semibold text-[#111827]">{patient.name || "Unnamed patient"}</h1>
        <p className="text-sm text-[#6B7280]">
          {patient.public_id || "No patient ID"} · {patient.source_label} · {patient.is_active ? "Active" : "Inactive"}
        </p>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">Mobile</div>
          <div className="mt-1 text-lg font-semibold text-[#111827]">{patient.mobile || "—"}</div>
        </div>
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">City / Pincode</div>
          <div className="mt-1 text-lg font-semibold text-[#111827]">
            {patient.city || "—"} {patient.pincode ? `· ${patient.pincode}` : ""}
          </div>
        </div>
        <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
          <div className="text-xs uppercase tracking-wide text-[#6B7280]">Original creator</div>
          <div className="mt-1 text-lg font-semibold text-[#111827]">{patient.creator_name || "—"}</div>
        </div>
      </div>

      <SectionCard title="Family profiles" subtitle="Identity fields only. Clinical records are not shown.">
        {patient.profiles.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No profiles on this account.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Relation</th>
                  <th className="px-4 py-3">Patient ID</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody>
                {patient.profiles.map((profile) => (
                  <tr key={profile.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">{profile.name}</td>
                    <td className="px-4 py-3">{profile.relation}</td>
                    <td className="px-4 py-3">{profile.public_id || "—"}</td>
                    <td className="px-4 py-3">{profile.is_active ? "Active" : "Inactive"}</td>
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
