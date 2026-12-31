"use client";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  activateLab,
  activateLabBranch,
  approveLab,
  deactivateLab,
  deactivateLabBranch,
  labApiError,
  rejectLab,
} from "@/lib/superadmin/labs";
import { useState } from "react";

type LabReviewActionsProps = {
  organisationId?: string;
  branchId?: string;
  approvalStatus: string;
  orderReceiving: boolean;
  compact?: boolean;
  onChanged?: () => void;
};

export function LabReviewActions({
  organisationId,
  branchId,
  approvalStatus,
  orderReceiving,
  compact = false,
  onChanged,
}: LabReviewActionsProps) {
  const [rejectReason, setRejectReason] = useState("");
  const [deactivateReason, setDeactivateReason] = useState("");
  const [pending, setPending] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const pendingApproval = approvalStatus === "PENDING" || approvalStatus === "UNDER_REVIEW";
  const approved = approvalStatus === "APPROVED";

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
      setError(labApiError(err));
    } finally {
      setPending(null);
    }
  };

  return (
    <div className={compact ? "space-y-2" : "space-y-3"}>
      <div className="flex flex-wrap gap-2">
        {organisationId && pendingApproval ? (
          <Button
            size={compact ? "sm" : "default"}
            disabled={Boolean(pending)}
            onClick={() => run("Approve", () => approveLab(organisationId), "Approve this lab registration?")}
          >
            Approve
          </Button>
        ) : null}
        {organisationId && pendingApproval ? (
          <Button
            size={compact ? "sm" : "default"}
            variant="outline"
            disabled={Boolean(pending)}
            onClick={() => {
              if (!rejectReason.trim()) {
                setError("Enter a rejection reason before rejecting.");
                return;
              }
              run("Reject", () => rejectLab(organisationId, rejectReason.trim()), "Reject this lab registration?");
            }}
          >
            Reject
          </Button>
        ) : null}
        {approved && !orderReceiving ? (
          <Button
            size={compact ? "sm" : "default"}
            disabled={Boolean(pending)}
            onClick={() =>
              run(
                "Activate",
                () => (branchId ? activateLabBranch(branchId) : activateLab(organisationId as string)),
                "Activate order receiving?",
              )
            }
          >
            Activate
          </Button>
        ) : null}
        {approved && orderReceiving ? (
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
                () =>
                  branchId
                    ? deactivateLabBranch(branchId, deactivateReason.trim())
                    : deactivateLab(organisationId as string, deactivateReason.trim()),
                "Deactivate order receiving? Existing orders stay unchanged.",
              );
            }}
          >
            Deactivate
          </Button>
        ) : null}
      </div>
      {organisationId && pendingApproval ? (
        <Input
          placeholder="Rejection reason"
          value={rejectReason}
          onChange={(event) => setRejectReason(event.target.value)}
        />
      ) : null}
      {approved && orderReceiving ? (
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
