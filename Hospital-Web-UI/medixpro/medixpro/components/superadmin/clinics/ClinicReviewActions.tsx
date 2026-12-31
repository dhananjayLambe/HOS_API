"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  activateClinic,
  approveClinic,
  clinicApiError,
  deactivateClinic,
  rejectClinic,
} from "@/lib/superadmin/clinics";
import { useState } from "react";

type ClinicReviewActionsProps = {
  clinicId: string;
  approvalStatus: string;
  accessStatus: string;
  compact?: boolean;
  onChanged?: () => void;
};

export function ClinicReviewActions({
  clinicId,
  approvalStatus,
  accessStatus,
  compact = false,
  onChanged,
}: ClinicReviewActionsProps) {
  const [rejectReason, setRejectReason] = useState("");
  const [deactivateReason, setDeactivateReason] = useState("");
  const [pending, setPending] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const pendingApproval = approvalStatus === "pending";
  const approved = approvalStatus === "approved";
  const accessActive = accessStatus === "active";

  const run = async (label: string, work: () => Promise<unknown>, confirmText?: string) => {
    if (confirmText && !window.confirm(confirmText)) return;
    setPending(label);
    setError("");
    setMessage("");
    try {
      await work();
      setMessage(`${label} completed.`);
      onChanged?.();
    } catch (err) {
      setError(clinicApiError(err));
    } finally {
      setPending(null);
    }
  };

  return (
    <div className={compact ? "space-y-2" : "space-y-3"}>
      <div className="flex flex-wrap gap-2">
        {pendingApproval ? (
          <Button
            size={compact ? "sm" : "default"}
            disabled={Boolean(pending)}
            onClick={() => run("Approve", () => approveClinic(clinicId), "Approve this clinic registration?")}
          >
            Approve
          </Button>
        ) : null}
        {pendingApproval ? (
          <Button
            size={compact ? "sm" : "default"}
            variant="outline"
            disabled={Boolean(pending)}
            onClick={() => {
              if (!rejectReason.trim()) {
                setError("Enter a rejection reason before rejecting.");
                return;
              }
              run("Reject", () => rejectClinic(clinicId, rejectReason.trim()), "Reject this clinic registration?");
            }}
          >
            Reject
          </Button>
        ) : null}
        {approved && !accessActive ? (
          <Button
            size={compact ? "sm" : "default"}
            disabled={Boolean(pending)}
            onClick={() => run("Activate", () => activateClinic(clinicId), "Activate clinic access?")}
          >
            Activate
          </Button>
        ) : null}
        {approved && accessActive ? (
          <Button
            size={compact ? "sm" : "default"}
            variant="outline"
            disabled={Boolean(pending)}
            onClick={() => {
              if (!deactivateReason.trim()) {
                setError("Enter a deactivation reason before deactivating.");
                return;
              }
              run(
                "Deactivate",
                () => deactivateClinic(clinicId, deactivateReason.trim()),
                "Deactivate clinic access? Login will be blocked.",
              );
            }}
          >
            Deactivate
          </Button>
        ) : null}
      </div>
      {pendingApproval ? (
        <Input
          placeholder="Rejection reason"
          value={rejectReason}
          onChange={(event) => setRejectReason(event.target.value)}
        />
      ) : null}
      {approved && accessActive ? (
        <Input
          placeholder="Deactivation reason"
          value={deactivateReason}
          onChange={(event) => setDeactivateReason(event.target.value)}
        />
      ) : null}
      {error ? <div className="text-sm text-red-600">{error}</div> : null}
      {message ? <div className="text-sm text-green-700">{message}</div> : null}
    </div>
  );
}
