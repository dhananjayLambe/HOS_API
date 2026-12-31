"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { LabReviewActions } from "@/components/superadmin/labs/LabReviewActions";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminLabBranches,
  fetchSuperAdminLabs,
  type LabListView,
  type SuperAdminLabBranchRow,
  type SuperAdminLabRow,
} from "@/lib/superadmin/labs";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

const VIEWS: Array<{ id: LabListView; label: string }> = [
  { id: "all", label: "All Labs" },
  { id: "pending", label: "Pending" },
  { id: "approved", label: "Approved" },
  { id: "rejected", label: "Rejected" },
  { id: "inactive", label: "Orders Off" },
  { id: "active", label: "Orders On" },
];

export function SuperAdminLabsPage() {
  const [tab, setTab] = useState<"organisations" | "branches" | "approvals">("organisations");
  const [view, setView] = useState<LabListView>("all");
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [pincode, setPincode] = useState("");
  const [page, setPage] = useState(1);
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["super-admin-labs", view, search, city, pincode, page, tab],
    queryFn: () =>
      fetchSuperAdminLabs({
        view: tab === "approvals" ? "pending" : view,
        search: search || undefined,
        city: city || undefined,
        pincode: pincode || undefined,
        page,
        page_size: 20,
      }),
    retry: false,
    placeholderData: keepPreviousData,
    enabled: tab !== "branches",
  });

  const branchQuery = useQuery({
    queryKey: ["super-admin-lab-branches", search, city, pincode, page],
    queryFn: () =>
      fetchSuperAdminLabBranches({
        search: search || undefined,
        city: city || undefined,
        pincode: pincode || undefined,
        page,
        page_size: 20,
      }),
    retry: false,
    enabled: tab === "branches",
  });

  const counts = query.data?.counts;
  const rows = query.data?.results ?? [];
  const totalPages = Math.max(1, Math.ceil((query.data?.count ?? 0) / 20));
  const branchRows = branchQuery.data?.results ?? [];

  const countCards = useMemo(
    () => [
      { label: "Total", value: counts?.total ?? 0, view: "all" as LabListView },
      { label: "Pending", value: counts?.pending ?? 0, view: "pending" as LabListView },
      { label: "Approved", value: counts?.approved ?? 0, view: "approved" as LabListView },
      { label: "Rejected", value: counts?.rejected ?? 0, view: "rejected" as LabListView },
    ],
    [counts],
  );

  const selectView = (nextView: LabListView) => {
    setView(nextView);
    setPage(1);
  };

  const accessDenied =
    (query.isError && axios.isAxiosError(query.error) && query.error.response?.status === 403) ||
    (branchQuery.isError && axios.isAxiosError(branchQuery.error) && branchQuery.error.response?.status === 403);
  if (accessDenied) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Lab" />;
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Lab</h1>
        <p className="text-sm text-[#6B7280]">Review lab organisations, branches, approval, pricing, and order receiving.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        <Button
          variant={tab === "organisations" ? "default" : "outline"}
          size="sm"
          onClick={() => {
            setTab("organisations");
            setPage(1);
          }}
        >
          Organisations
        </Button>
        <Button
          variant={tab === "branches" ? "default" : "outline"}
          size="sm"
          onClick={() => {
            setTab("branches");
            setPage(1);
          }}
        >
          Branches
        </Button>
        <Button
          variant={tab === "approvals" ? "default" : "outline"}
          size="sm"
          onClick={() => {
            setTab("approvals");
            setPage(1);
          }}
        >
          Approvals
        </Button>
      </div>

      {tab !== "branches" ? (
        <div className="grid gap-3 md:grid-cols-4">
          {countCards.map((card) => {
            const selected = view === card.view;
            return (
              <button
                key={card.label}
                type="button"
                onClick={() => selectView(card.view)}
                className={`rounded-2xl border p-4 text-left transition ${
                  selected ? "border-[#111827] bg-[#111827] text-white" : "border-[#E5E7EB] bg-white hover:border-[#111827]"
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
      ) : null}

      {tab !== "branches" && tab !== "approvals" ? (
        <div className="flex flex-wrap gap-2">
          {VIEWS.map((item) => (
            <Button key={item.id} variant={view === item.id ? "default" : "outline"} size="sm" onClick={() => selectView(item.id)}>
              {item.label}
            </Button>
          ))}
        </div>
      ) : null}

      <SectionCard title={tab === "branches" ? "Branch list" : "Lab list"} subtitle="Search by name, city, or pincode.">
        <div className="grid gap-3 p-4 md:grid-cols-3">
          <Input
            placeholder="Search"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
          <Input
            placeholder="City"
            value={city}
            onChange={(e) => {
              setCity(e.target.value);
              setPage(1);
            }}
          />
          <Input
            placeholder="Pincode"
            value={pincode}
            onChange={(e) => {
              setPincode(e.target.value);
              setPage(1);
            }}
          />
        </div>
        {tab === "branches" ? (
          branchQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading branches…</div>
          ) : branchQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load branches.</div>
          ) : branchRows.length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No branches match this view.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Branch</th>
                    <th className="px-4 py-3">Code</th>
                    <th className="px-4 py-3">Organisation</th>
                    <th className="px-4 py-3">City</th>
                    <th className="px-4 py-3">Orders</th>
                  </tr>
                </thead>
                <tbody>
                  {branchRows.map((row: SuperAdminLabBranchRow) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link className="font-medium text-[#111827] hover:underline" href={`/super-admin-dashboard/labs/branches/${row.id}/`}>
                          {row.branch_name}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{row.branch_code}</td>
                      <td className="px-4 py-3">{row.organization_name}</td>
                      <td className="px-4 py-3">{row.city || "—"}</td>
                      <td className="px-4 py-3">{row.is_active_for_orders ? "On" : "Off"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : query.isPending ? (
          <div className="p-4 text-sm text-[#6B7280]">Loading labs…</div>
        ) : query.isError ? (
          <div className="p-4 text-sm text-red-600">Unable to load labs.</div>
        ) : rows.length === 0 ? (
          <div className="p-4 text-sm text-[#6B7280]">No labs match this view.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                <tr>
                  <th className="px-4 py-3">Lab</th>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Pincode</th>
                  <th className="px-4 py-3">Approval</th>
                  <th className="px-4 py-3">Orders</th>
                  <th className="px-4 py-3">Documents</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row: SuperAdminLabRow) => (
                  <tr key={row.id} className="border-t border-[#E5E7EB]">
                    <td className="px-4 py-3">
                      <Link className="font-medium text-[#111827] hover:underline" href={`/super-admin-dashboard/labs/${row.id}/`}>
                        {row.name}
                      </Link>
                      <div className="text-xs text-[#6B7280]">{row.admin_name || "No lab admin"}</div>
                    </td>
                    <td className="px-4 py-3">{row.code}</td>
                    <td className="px-4 py-3">{row.city || "—"}</td>
                    <td className="px-4 py-3">{row.pincode || "—"}</td>
                    <td className="px-4 py-3">{row.status}</td>
                    <td className="px-4 py-3">{row.is_active_for_orders ? "On" : "Off"}</td>
                    <td className="px-4 py-3">
                      {row.unverified_documents} unverified / {row.document_count}
                    </td>
                    <td className="px-4 py-3">
                      <LabReviewActions
                        organisationId={row.id}
                        approvalStatus={row.status}
                        orderReceiving={row.is_active_for_orders}
                        compact
                        onChanged={() => queryClient.invalidateQueries({ queryKey: ["super-admin-labs"] })}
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
            Page {page} of {tab === "branches" ? Math.max(1, Math.ceil((branchQuery.data?.count ?? 0) / 20)) : totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={page >= (tab === "branches" ? Math.max(1, Math.ceil((branchQuery.data?.count ?? 0) / 20)) : totalPages)}
            onClick={() => setPage((value) => value + 1)}
          >
            Next
          </Button>
        </div>
      </SectionCard>
    </div>
  );
}
