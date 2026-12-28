"use client";

import { fetchOwnerDetail, fetchOwnerSummary, type OwnerDetail, type OwnerSummary } from "@/lib/labs/api/owner-dashboard";
import { currentKolkataPeriod, monthQuery } from "@/lib/labs/dashboard/monthly-revenue";
import { useLabSession } from "@/lib/labs/session/lab-session-context";
import { sessionHasOperationalAccess } from "@/lib/labs/session/lab-session-types";
import axios from "axios";
import { useCallback, useEffect, useState } from "react";

const initial = currentKolkataPeriod();

export function useMonthlyRevenue() {
  const { data: session } = useLabSession();
  const operational = sessionHasOperationalAccess(session);
  const sessionBranchId = session?.branch?.id ?? "";
  const [year, setYear] = useState(initial.year);
  const [month, setMonth] = useState(initial.month);
  const [branchId, setBranchId] = useState("");
  const [summary, setSummary] = useState<OwnerSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const selectedBranchId = branchId || sessionBranchId;
  const monthValue = monthQuery(year, month);

  const refetch = useCallback(async (signal?: AbortSignal) => {
    if (!operational || !selectedBranchId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      setSummary(await fetchOwnerSummary(monthValue, selectedBranchId, signal));
    } catch (err) {
      if (axios.isCancel(err)) return;
      setSummary(null);
      setError("Could not load monthly revenue.");
    } finally {
      setLoading(false);
    }
  }, [monthValue, operational, selectedBranchId]);

  useEffect(() => {
    const controller = new AbortController();
    void refetch(controller.signal);
    return () => controller.abort();
  }, [refetch]);

  const loadDetail = useCallback(
    (group: "test" | "order"): Promise<OwnerDetail> => fetchOwnerDetail(monthValue, selectedBranchId, group),
    [monthValue, selectedBranchId],
  );

  const refresh = useCallback(() => {
    void refetch();
  }, [refetch]);

  return {
    year,
    setYear,
    month,
    setMonth,
    branchId: selectedBranchId,
    setBranchId,
    summary,
    loading,
    error,
    refetch: refresh,
    loadDetail,
    canSelectAllBranches: Boolean(session?.lab_user?.is_primary_admin),
  };
}
