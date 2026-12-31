"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  approveDoctor,
  deactivateDoctor,
  deleteDoctorApplication,
  doctorApiError,
  rejectDoctor,
} from "@/lib/superadmin/doctors";
import { useState } from "react";

type DoctorReviewActionsProps = {
  doctorId: string;
  applicationStatus: string;
  accountAccessStatus: string;
  compact?: boolean;
  onChanged?: () => void;
  onDeleted?: () => void;
};

export function DoctorReviewActions({
  doctorId,
  applicationStatus,
  accountAccessStatus,
  compact = false,
  onChanged,
  onDeleted,
}: DoctorReviewActionsProps) {
  const [reason, setReason] = useState("");
  const [pending, setPending] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const approved = applicationStatus === "approved";
  const canApprove = applicationStatus === "submitted" || applicationStatus === "resubmitted";
  const canDelete = !approved;

  const run = async (label: string, work: () => Promise<unknown>, confirmText?: string) => {
    if (confirmText && !window.confirm(confirmText)) return;
    setPending(label);
    setError("");
    setMessage("");
    try {
      await work();
      setMessage(`${label} completed.`);
      if (label === "Delete" && onDeleted) {
        onDeleted();
        return;
      }
      onChanged?.();
    } catch (err) {
      setError(doctorApiError(err));
    } finally {
      setPending(null);
    }
  };

  return (
    <div className={compact ? "space-y-2" : "space-y-3"}>
      <div className="flex flex-wrap gap-2">
        {canApprove ? (
          <Button
            size={compact ? "sm" : "default"}
            disabled={Boolean(pending)}
            onClick={() => run("Approve", () => approveDoctor(doctorId))}
          >
            Approve
          </Button>
        ) : approved ? (
          <div className="self-center text-sm text-green-700">Already approved</div>
        ) : null}
        <Button
          size={compact ? "sm" : "default"}
          variant="outline"
          disabled={Boolean(pending)}
          onClick={() => {
            if (!reason.trim()) {
              setError("Enter a rejection reason before rejecting.");
              return;
            }
            run("Reject", () => rejectDoctor(doctorId, reason.trim()), "Reject this doctor application?");
          }}
        >
          Reject
        </Button>
        {approved ? (
          <Button
            size={compact ? "sm" : "default"}
            variant="outline"
            disabled={Boolean(pending) || accountAccessStatus === "deactivated"}
            onClick={() =>
              run(
                "Remove",
                () => deactivateDoctor(doctorId),
                "Remove this doctor from the platform? Login will be blocked.",
              )
            }
          >
            Remove from platform
          </Button>
        ) : null}
        {canDelete ? (
          <Button
            size={compact ? "sm" : "default"}
            variant="outline"
            disabled={Boolean(pending)}
            onClick={() =>
              run("Delete", () => deleteDoctorApplication(doctorId), "Delete this registration request?")
            }
          >
            Delete request
          </Button>
        ) : null}
      </div>
      <Input
        placeholder="Rejection reason"
        value={reason}
        onChange={(event) => setReason(event.target.value)}
      />
      {error ? <div className="text-sm text-red-600">{error}</div> : null}
      {message ? <div className="text-sm text-green-700">{message}</div> : null}
    </div>
  );
}
