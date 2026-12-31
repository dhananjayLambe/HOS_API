"use client";

import { SectionCard } from "@/components/labs/premium/SectionCard";
import { ClinicReviewActions } from "@/components/superadmin/clinics/ClinicReviewActions";
import { fetchSuperAdminClinic } from "@/lib/superadmin/clinics";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";

export function SuperAdminClinicDetailPage({ clinicId }: { clinicId: string }) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: ["super-admin-clinic", clinicId],
    queryFn: () => fetchSuperAdminClinic(clinicId),
  });

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["super-admin-clinic", clinicId] });
    queryClient.invalidateQueries({ queryKey: ["super-admin-clinics"] });
  };

  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading clinic…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load clinic.</div>;

  const clinic = query.data;

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <Link href="/super-admin-dashboard/clinics/" className="text-sm text-[#6B7280] hover:underline">
            Back to clinics
          </Link>
          <h1 className="text-2xl font-semibold text-[#111827]">{clinic.name}</h1>
          <p className="text-sm text-[#6B7280]">
            {clinic.code || "No clinic code"} · {clinic.status} · {clinic.access_status}
          </p>
        </div>
        <ClinicReviewActions
          clinicId={clinic.id}
          approvalStatus={clinic.status}
          accessStatus={clinic.access_status}
          onChanged={refresh}
        />
      </div>

      {clinic.rejection_reason ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          Rejection reason: {clinic.rejection_reason}
        </div>
      ) : null}
      {clinic.access_reason ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          Access reason: {clinic.access_reason}
        </div>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2">
        <SectionCard title="Clinic information">
          <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
            <dt className="text-[#6B7280]">Primary contact</dt>
            <dd>{clinic.primary_contact}</dd>
            <dt className="text-[#6B7280]">Secondary contact</dt>
            <dd>{clinic.contact_number_secondary}</dd>
            <dt className="text-[#6B7280]">Email</dt>
            <dd>{clinic.email}</dd>
            <dt className="text-[#6B7280]">Website</dt>
            <dd>{clinic.website_url}</dd>
            <dt className="text-[#6B7280]">Registration number</dt>
            <dd>{clinic.registration_number || "—"}</dd>
            <dt className="text-[#6B7280]">GST number</dt>
            <dd>{clinic.gst_number}</dd>
            <dt className="text-[#6B7280]">Registered</dt>
            <dd>{clinic.registered_at || "—"}</dd>
          </dl>
        </SectionCard>
        <SectionCard title="Address">
          <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
            <dt className="text-[#6B7280]">Address</dt>
            <dd>{clinic.address?.address || "—"}</dd>
            <dt className="text-[#6B7280]">Address line 2</dt>
            <dd>{clinic.address?.address2 || "—"}</dd>
            <dt className="text-[#6B7280]">City</dt>
            <dd>{clinic.address?.city || clinic.city || "—"}</dd>
            <dt className="text-[#6B7280]">State</dt>
            <dd>{clinic.address?.state || "—"}</dd>
            <dt className="text-[#6B7280]">Pincode</dt>
            <dd>{clinic.address?.pincode || clinic.pincode || "—"}</dd>
            <dt className="text-[#6B7280]">Country</dt>
            <dd>{clinic.address?.country || "—"}</dd>
          </dl>
        </SectionCard>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <SectionCard title="Clinic profile">
          <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
            <dt className="text-[#6B7280]">About</dt>
            <dd>{clinic.profile?.about || "—"}</dd>
            <dt className="text-[#6B7280]">Established</dt>
            <dd>{clinic.profile?.established_year || "—"}</dd>
            <dt className="text-[#6B7280]">Profile completion</dt>
            <dd>{clinic.profile ? `${clinic.profile.profile_completion}%` : "—"}</dd>
            <dt className="text-[#6B7280]">Clinic KYC completed</dt>
            <dd>{clinic.kyc_completed ? "Yes" : "No"}</dd>
            <dt className="text-[#6B7280]">Clinic KYC verified</dt>
            <dd>{clinic.kyc_verified ? "Yes" : "No"}</dd>
          </dl>
        </SectionCard>
        <SectionCard title="Clinic administrator">
          {clinic.admin ? (
            <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
              <dt className="text-[#6B7280]">Name</dt>
              <dd>{clinic.admin.name || "—"}</dd>
              <dt className="text-[#6B7280]">Mobile</dt>
              <dd>{clinic.admin.mobile}</dd>
              <dt className="text-[#6B7280]">Email</dt>
              <dd>{clinic.admin.email}</dd>
              <dt className="text-[#6B7280]">KYA completed</dt>
              <dd>{clinic.admin.kya_completed ? "Yes" : "No"}</dd>
              <dt className="text-[#6B7280]">KYA verified</dt>
              <dd>{clinic.admin.kya_verified ? "Yes" : "No"}</dd>
              <dt className="text-[#6B7280]">KYA approval date</dt>
              <dd>{clinic.admin.approval_date || "—"}</dd>
            </dl>
          ) : (
            <div className="p-4 text-sm text-[#6B7280]">No clinic administrator is linked to this clinic.</div>
          )}
        </SectionCard>
      </div>

      <SectionCard title="Approval and access history">
        <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
          <dt className="text-[#6B7280]">Approval status</dt>
          <dd>{clinic.status}</dd>
          <dt className="text-[#6B7280]">Reviewed by</dt>
          <dd>{clinic.reviewed_by || "—"}</dd>
          <dt className="text-[#6B7280]">Reviewed at</dt>
          <dd>{clinic.reviewed_at || "—"}</dd>
          <dt className="text-[#6B7280]">Access status</dt>
          <dd>{clinic.access_status}</dd>
          <dt className="text-[#6B7280]">Access changed by</dt>
          <dd>{clinic.access_changed_by || "—"}</dd>
          <dt className="text-[#6B7280]">Access changed at</dt>
          <dd>{clinic.access_changed_at || "—"}</dd>
        </dl>
      </SectionCard>
    </div>
  );
}
