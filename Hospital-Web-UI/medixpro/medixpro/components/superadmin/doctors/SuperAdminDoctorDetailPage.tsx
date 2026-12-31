"use client";

import { SectionCard } from "@/components/labs/premium/SectionCard";
import { DoctorReviewActions } from "@/components/superadmin/doctors/DoctorReviewActions";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  addDoctorReviewNote,
  assignDoctorReviewer,
  doctorApiError,
  fetchDoctorDocumentBlob,
  fetchLegacyDoctorDocumentBlob,
  fetchMembershipDoctorDocumentBlob,
  fetchSuperAdminDoctor,
  requestDoctorCorrection,
  reviewDoctorDocument,
  type UploadedDocument,
} from "@/lib/superadmin/doctors";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useState } from "react";

async function blobApiError(error: unknown): Promise<string> {
  if (axios.isAxiosError(error) && error.response?.data instanceof Blob) {
    try {
      const parsed = JSON.parse(await error.response.data.text()) as { error?: string };
      if (parsed.error) return parsed.error;
    } catch {
      return "Unable to open document.";
    }
  }
  return doctorApiError(error);
}

export function SuperAdminDoctorDetailPage({ doctorId }: { doctorId: string }) {
  const queryClient = useQueryClient();
  const [note, setNote] = useState("");
  const [reason, setReason] = useState("");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [documentError, setDocumentError] = useState("");
  const query = useQuery({
    queryKey: ["super-admin-doctor", doctorId],
    queryFn: () => fetchSuperAdminDoctor(doctorId),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["super-admin-doctor", doctorId] });

  const action = useMutation({
    mutationFn: async (payload: { type: string; documentId?: string; status?: string }) => {
      if (payload.type === "note") return addDoctorReviewNote(doctorId, note);
      if (payload.type === "assign") return assignDoctorReviewer(doctorId);
      if (payload.type === "correction") return requestDoctorCorrection(doctorId, note);
      if (payload.type === "review" && payload.documentId && payload.status) {
        return reviewDoctorDocument(doctorId, payload.documentId, payload.status, reason);
      }
      return null;
    },
    onSuccess: () => {
      refresh();
    },
  });

  const openUploadedDocument = async (doc: UploadedDocument, download = false) => {
    setDocumentError("");
    try {
      let blob: Blob;
      if (doc.source === "version" && doc.document_id) {
        blob = await fetchDoctorDocumentBlob(doctorId, doc.document_id, download);
      } else if (doc.kind === "membership" && doc.membership_id) {
        blob = await fetchMembershipDoctorDocumentBlob(doctorId, doc.membership_id, download);
      } else {
        blob = await fetchLegacyDoctorDocumentBlob(doctorId, doc.kind, download, doc.education_id || undefined);
      }
      const url = URL.createObjectURL(blob);
      if (download) {
        const link = document.createElement("a");
        link.href = url;
        link.download = doc.original_name || "doctor-document";
        link.click();
        return;
      }
      setPreviewUrl(url);
    } catch (error) {
      setDocumentError(await blobApiError(error));
    }
  };

  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading doctor…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load doctor.</div>;

  const doctor = query.data;
  const checklist = doctor.document_checklist ?? [];

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <Link href="/super-admin-dashboard/doctors/" className="text-sm text-[#6B7280] hover:underline">
            Back to doctors
          </Link>
          <h1 className="text-2xl font-semibold text-[#111827]">{doctor.name}</h1>
          <p className="text-sm text-[#6B7280]">
            {doctor.application_reference} · {doctor.application_status} · {doctor.kyc_overall_status}
          </p>
        </div>
        <DoctorReviewActions
          doctorId={doctor.id}
          applicationStatus={doctor.application_status}
          accountAccessStatus={doctor.account_access_status}
          onChanged={() => {
            refresh();
            queryClient.invalidateQueries({ queryKey: ["super-admin-doctors"] });
          }}
          onDeleted={() => {
            window.location.href = "/super-admin-dashboard/doctors/";
          }}
        />
      </div>

      {doctor.duplicate_warning ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          Duplicate identity or registration details were flagged for review.
        </div>
      ) : null}

      <SectionCard
        title="Documents"
        subtitle="Approval needs PAN, Aadhaar, and the medical registration certificate. Education, profile photo, and digital signature can be uploaded after the doctor logs in."
      >
        <div id="documents" className="space-y-3 p-4">
          {checklist.map((item) => {
            const uploadedAfterLogin = ["education", "photo", "signature"].includes(item.kind);
            return (
            <div
              key={`${item.kind}-${item.education_id || ""}-${item.membership_id || ""}-${item.label}`}
              className="rounded-xl border p-3 text-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-medium">{item.label}</div>
                  <div className={item.uploaded ? "text-green-700" : "text-[#6B7280]"}>
                    {item.uploaded
                      ? "Uploaded"
                      : uploadedAfterLogin
                        ? "Not uploaded · uploaded after login"
                        : "Not uploaded"}
                  </div>
                </div>
              </div>
              {item.files.map((file) => (
                <div key={file.id} className="mt-2 flex flex-wrap items-center justify-between gap-2">
                  <div className="text-[#6B7280]">
                    {file.original_name}
                    {file.status ? ` · ${file.status}` : ""}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" onClick={() => openUploadedDocument(file)}>
                      View
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => openUploadedDocument(file, true)}>
                      Download
                    </Button>
                    {file.can_review && file.document_id ? (
                      <>
                        <Button
                          size="sm"
                          onClick={() => action.mutate({ type: "review", documentId: file.document_id || undefined, status: "verified" })}
                        >
                          Verify
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            action.mutate({ type: "review", documentId: file.document_id || undefined, status: "reupload_required" })
                          }
                        >
                          Request re-upload
                        </Button>
                      </>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
            );
          })}
          {documentError ? <div className="text-sm text-red-600">{documentError}</div> : null}
          {previewUrl ? (
            <iframe title="Document preview" src={previewUrl} className="h-[480px] w-full rounded-xl border" />
          ) : null}
        </div>
      </SectionCard>

      <div className="grid gap-4 md:grid-cols-2">
        <SectionCard title="Application">
          <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
            <dt className="text-[#6B7280]">Mobile</dt>
            <dd>{doctor.mobile}</dd>
            <dt className="text-[#6B7280]">Email</dt>
            <dd>{doctor.email}</dd>
            <dt className="text-[#6B7280]">Specialty</dt>
            <dd>{doctor.specialty}</dd>
            <dt className="text-[#6B7280]">Location</dt>
            <dd>
              {doctor.city || "—"} {doctor.pincode || ""}
            </dd>
            <dt className="text-[#6B7280]">PAN</dt>
            <dd>{doctor.pan_card_number}</dd>
            <dt className="text-[#6B7280]">Aadhaar</dt>
            <dd>{doctor.aadhar_card_number}</dd>
            <dt className="text-[#6B7280]">Registration</dt>
            <dd>{doctor.medical_registration_number}</dd>
            <dt className="text-[#6B7280]">Council</dt>
            <dd>{doctor.medical_council}</dd>
            <dt className="text-[#6B7280]">Access</dt>
            <dd>{doctor.account_access_status}</dd>
          </dl>
        </SectionCard>
        <SectionCard title="Completeness checklist">
          <ul className="space-y-2 p-4 text-sm">
            <li>Documents complete: {doctor.completeness.documents_complete ? "Yes" : "No"}</li>
            <li>Professional address: {doctor.completeness.has_address ? "Yes" : "No"}</li>
            <li>Specialty selected: {doctor.completeness.has_specialty ? "Yes" : "No"}</li>
            <li>Education records: {doctor.completeness.education_count}</li>
          </ul>
        </SectionCard>
      </div>

      <SectionCard title="Education">
        <div className="space-y-2 p-4 text-sm">
          {doctor.education.map((item) => (
            <div key={item.id}>
              {item.qualification} · {item.institute} · {item.year_of_completion}
            </div>
          ))}
        </div>
      </SectionCard>

      <SectionCard title="Review actions">
        <div className="space-y-3 p-4">
          <Textarea placeholder="Internal note or correction request" value={note} onChange={(e) => setNote(e.target.value)} />
          <Input placeholder="Document re-upload reason" value={reason} onChange={(e) => setReason(e.target.value)} />
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => action.mutate({ type: "note" })}>
              Add note
            </Button>
            <Button variant="outline" onClick={() => action.mutate({ type: "assign" })}>
              Assign to me
            </Button>
            <Button variant="outline" onClick={() => action.mutate({ type: "correction" })}>
              Request correction
            </Button>
          </div>
          {action.isError ? <div className="text-sm text-red-600">{doctorApiError(action.error)}</div> : null}
        </div>
      </SectionCard>

      <SectionCard title="Document versions">
        <div className="space-y-2 p-4 text-sm">
          {doctor.document_versions.map((item) => (
            <div key={item.id}>
              {item.kind} v{item.version} · {item.status} {item.is_current ? "(current)" : "(previous)"}
            </div>
          ))}
        </div>
      </SectionCard>

      <SectionCard title="Internal notes">
        <div className="space-y-2 p-4 text-sm">
          {doctor.notes.map((item) => (
            <div key={item.id}>
              {item.note} · {item.author}
            </div>
          ))}
        </div>
      </SectionCard>

      <SectionCard title="Review timeline">
        <div className="space-y-2 p-4 text-sm">
          {doctor.timeline.map((item) => (
            <div key={item.id}>
              {item.action} · {item.actor || "system"} · {item.created_at}
            </div>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}
