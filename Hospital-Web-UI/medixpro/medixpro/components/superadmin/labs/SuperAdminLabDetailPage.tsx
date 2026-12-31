"use client";

import { SectionCard } from "@/components/labs/premium/SectionCard";
import { LabOperationsCard } from "@/components/superadmin/labs/LabOperationsCard";
import { LabReviewActions } from "@/components/superadmin/labs/LabReviewActions";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchLabDocumentBlob,
  fetchSuperAdminLab,
  labApiError,
  labBlobApiError,
  reviewLabDocument,
  type SuperAdminLabDocument,
} from "@/lib/superadmin/labs";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";

export function SuperAdminLabDetailPage({ organisationId }: { organisationId: string }) {
  const queryClient = useQueryClient();
  const [rejectNotes, setRejectNotes] = useState<Record<string, string>>({});
  const [docError, setDocError] = useState("");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewLabel, setPreviewLabel] = useState("");
  const [reviewingId, setReviewingId] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["super-admin-lab", organisationId],
    queryFn: () => fetchSuperAdminLab(organisationId),
  });

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["super-admin-lab", organisationId] });
    queryClient.invalidateQueries({ queryKey: ["super-admin-labs"] });
  };

  const openDocument = async (doc: SuperAdminLabDocument, download = false) => {
    setDocError("");
    const isPdf = (doc.storage_path || "").toLowerCase().endsWith(".pdf");
    try {
      const blob = await fetchLabDocumentBlob(organisationId, doc.id, download);
      const header = new Uint8Array(await blob.slice(0, 5).arrayBuffer());
      const pdfHeader = String.fromCharCode(...header);
      if (isPdf && pdfHeader !== "%PDF-") {
        setDocError("The uploaded file is not a readable PDF.");
        return;
      }
      const typedBlob =
        blob.type && blob.type !== "application/json" && blob.type !== "application/octet-stream"
          ? blob
          : new Blob([blob], { type: isPdf ? "application/pdf" : blob.type || "application/octet-stream" });
      const url = URL.createObjectURL(typedBlob);
      if (download) {
        const link = document.createElement("a");
        link.href = url;
        link.download = doc.storage_path?.split("/").pop() || "lab-document";
        link.click();
        URL.revokeObjectURL(url);
        return;
      }
      setPreviewUrl((current) => {
        if (current?.startsWith("blob:")) URL.revokeObjectURL(current);
        return url;
      });
      setPreviewLabel(doc.document_type);
    } catch (error) {
      setDocError(await labBlobApiError(error));
    }
  };

  if (query.isPending) return <div className="text-sm text-[#6B7280]">Loading lab…</div>;
  if (query.isError || !query.data) return <div className="text-sm text-red-600">Unable to load lab.</div>;

  const lab = query.data;

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <Link href="/super-admin-dashboard/labs/" className="text-sm text-[#6B7280] hover:underline">
            Back to labs
          </Link>
          <h1 className="text-2xl font-semibold text-[#111827]">{lab.name}</h1>
          <p className="text-sm text-[#6B7280]">
            {lab.code} · {lab.status} · orders {lab.is_active_for_orders ? "on" : "off"}
          </p>
        </div>
        <LabReviewActions
          organisationId={lab.id}
          approvalStatus={lab.status}
          orderReceiving={lab.is_active_for_orders}
          onChanged={refresh}
        />
      </div>

      {lab.rejection_reason ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          Rejection reason: {lab.rejection_reason}
        </div>
      ) : null}

      <LabOperationsCard operations={lab.operations} />

      <div className="grid gap-4 md:grid-cols-2">
        <SectionCard title="Organisation information">
          <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
            <dt className="text-[#6B7280]">Owner</dt>
            <dd>{lab.owner_name}</dd>
            <dt className="text-[#6B7280]">Contact</dt>
            <dd>{lab.primary_contact}</dd>
            <dt className="text-[#6B7280]">Email</dt>
            <dd>{lab.email || "—"}</dd>
            <dt className="text-[#6B7280]">License</dt>
            <dd>{lab.license_number || "—"}</dd>
            <dt className="text-[#6B7280]">GST</dt>
            <dd>{lab.gst_number || "—"}</dd>
            <dt className="text-[#6B7280]">Verified</dt>
            <dd>{lab.is_verified ? "Yes" : "No"}</dd>
            <dt className="text-[#6B7280]">Onboarding completed</dt>
            <dd>{lab.onboarding_completed ? "Yes" : "No"}</dd>
            <dt className="text-[#6B7280]">Approved by</dt>
            <dd>{lab.approved_by || "—"}</dd>
            <dt className="text-[#6B7280]">Approved at</dt>
            <dd>{lab.approved_at || "—"}</dd>
          </dl>
        </SectionCard>
        <SectionCard title="Lab administrator">
          {lab.admin ? (
            <dl className="grid grid-cols-2 gap-2 p-4 text-sm">
              <dt className="text-[#6B7280]">Name</dt>
              <dd>{lab.admin.name || "—"}</dd>
              <dt className="text-[#6B7280]">Mobile</dt>
              <dd>{lab.admin.mobile}</dd>
              <dt className="text-[#6B7280]">Login active</dt>
              <dd>{lab.admin.user_is_active ? "Yes" : "No"}</dd>
            </dl>
          ) : (
            <div className="p-4 text-sm text-[#6B7280]">No lab administrator is linked to this organisation.</div>
          )}
        </SectionCard>
      </div>

      <SectionCard title="Documents">
        {docError ? <div className="px-4 pt-4 text-sm text-red-600">{docError}</div> : null}
        {lab.documents.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No documents uploaded.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Media path</th>
                  <th className="px-4 py-3">Verified</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {lab.documents.map((doc) => (
                  <tr key={doc.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">{doc.document_type}</td>
                    <td className="px-4 py-3 font-mono text-xs text-[#6B7280]">{doc.storage_path || "—"}</td>
                    <td className="px-4 py-3">
                      {doc.is_verified ? "Yes" : "No"}
                      {doc.verification_notes ? (
                        <div className="text-xs text-[#6B7280]">{doc.verification_notes}</div>
                      ) : null}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-2">
                        <Button size="sm" variant="outline" onClick={() => openDocument(doc)}>
                          View
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => openDocument(doc, true)}>
                          Download
                        </Button>
                        <Button
                          size="sm"
                          disabled={reviewingId === doc.id}
                          onClick={async () => {
                            try {
                              setDocError("");
                              setReviewingId(doc.id);
                              await reviewLabDocument(lab.id, doc.id, "verified");
                              refresh();
                            } catch (err) {
                              setDocError(labApiError(err));
                            } finally {
                              setReviewingId(null);
                            }
                          }}
                        >
                          Verify
                        </Button>
                        <Input
                          placeholder="Reject reason"
                          value={rejectNotes[doc.id] || ""}
                          onChange={(event) => setRejectNotes((current) => ({ ...current, [doc.id]: event.target.value }))}
                        />
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={reviewingId === doc.id}
                          onClick={async () => {
                            try {
                              setDocError("");
                              setReviewingId(doc.id);
                              await reviewLabDocument(lab.id, doc.id, "rejected", rejectNotes[doc.id] || "");
                              refresh();
                            } catch (err) {
                              setDocError(labApiError(err));
                            } finally {
                              setReviewingId(null);
                            }
                          }}
                        >
                          Reject
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {previewUrl ? (
          <div className="space-y-2 border-t border-[#E5E7EB] p-4">
            <div className="text-sm text-[#6B7280]">{previewLabel} preview</div>
            <iframe title="Lab document preview" src={previewUrl} className="h-[480px] w-full rounded-xl border bg-white" />
          </div>
        ) : null}
      </SectionCard>

      <SectionCard title="Branches">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Branch</th>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">City</th>
                <th className="px-4 py-3">Orders</th>
              </tr>
            </thead>
            <tbody>
              {lab.branches.map((branch) => (
                <tr key={branch.id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">
                    <Link className="font-medium hover:underline" href={`/super-admin-dashboard/labs/branches/${branch.id}/`}>
                      {branch.branch_name}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{branch.branch_code}</td>
                  <td className="px-4 py-3">{branch.city || "—"}</td>
                  <td className="px-4 py-3">{branch.is_active_for_orders ? "On" : "Off"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
