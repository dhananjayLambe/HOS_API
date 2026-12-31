"use client";

import { SectionCard } from "@/components/labs/premium/SectionCard";
import { LabOperationsCard } from "@/components/superadmin/labs/LabOperationsCard";
import { LabReviewActions } from "@/components/superadmin/labs/LabReviewActions";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  checkBranchReadiness,
  confirmBranchPricingImport,
  downloadBranchPricingTemplate,
  fetchBranchPricing,
  fetchBranchPricingHistory,
  fetchSuperAdminLabBranch,
  labApiError,
  labBlobApiError,
  previewBranchPricingImport,
  updateBranchPricing,
  updateLabBranch,
  type SuperAdminLabBranchDetail,
  type SuperAdminLabPricingRow,
} from "@/lib/superadmin/labs";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useState } from "react";

type BranchForm = {
  address_line_1: string;
  address_line_2: string;
  landmark: string;
  city: string;
  state: string;
  pincode: string;
  country: string;
  opening_time: string;
  closing_time: string;
  home_collection_available: boolean;
  walk_in_collection_available: boolean;
  emergency_collection_available: boolean;
  home_collection_radius_km: string;
  report_delivery_hours: string;
  accepts_online_orders: boolean;
};

function branchFormFromDetail(branch: SuperAdminLabBranchDetail): BranchForm {
  return {
    address_line_1: branch.address?.address_line_1 || "",
    address_line_2: branch.address?.address_line_2 || "",
    landmark: branch.address?.landmark || "",
    city: branch.address?.city || "",
    state: branch.address?.state || "",
    pincode: branch.address?.pincode || "",
    country: branch.address?.country || "India",
    opening_time: (branch.opening_time || "").slice(0, 5),
    closing_time: (branch.closing_time || "").slice(0, 5),
    home_collection_available: branch.home_collection_available,
    walk_in_collection_available: branch.walk_in_collection_available,
    emergency_collection_available: branch.emergency_collection_available,
    home_collection_radius_km: String(branch.home_collection_radius_km ?? ""),
    report_delivery_hours: String(branch.report_delivery_hours ?? ""),
    accepts_online_orders: branch.accepts_online_orders,
  };
}

function formatHistoryChange(change: { field: string; from: unknown; to: unknown }) {
  return `${change.field}: ${change.from ?? "—"} → ${change.to ?? "—"}`;
}

export function SuperAdminLabBranchDetailPage({ branchId }: { branchId: string }) {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [pricingSearch, setPricingSearch] = useState("");
  const [pricingPage, setPricingPage] = useState(1);
  const [edit, setEdit] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<{
    serviceName: string;
    rows: Awaited<ReturnType<typeof fetchBranchPricingHistory>>["results"];
    events: Awaited<ReturnType<typeof fetchBranchPricingHistory>>["events"];
  } | null>(null);
  const [branchForm, setBranchForm] = useState<BranchForm | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<Awaited<ReturnType<typeof previewBranchPricingImport>> | null>(null);
  const [importing, setImporting] = useState(false);
  const [pincode, setPincode] = useState("");
  const [tests, setTests] = useState("");
  const [home, setHome] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [readiness, setReadiness] = useState<Awaited<ReturnType<typeof checkBranchReadiness>> | null>(null);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [savingBranch, setSavingBranch] = useState(false);

  const branchQuery = useQuery({
    queryKey: ["super-admin-lab-branch", branchId],
    queryFn: () => fetchSuperAdminLabBranch(branchId),
  });
  const pricingQuery = useQuery({
    queryKey: ["super-admin-lab-branch-pricing", branchId, statusFilter, pricingSearch, pricingPage],
    queryFn: () =>
      fetchBranchPricing(branchId, {
        status: statusFilter || undefined,
        search: pricingSearch || undefined,
        page: pricingPage,
        page_size: 50,
      }),
    placeholderData: keepPreviousData,
  });

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["super-admin-lab-branch", branchId] });
    queryClient.invalidateQueries({ queryKey: ["super-admin-lab-branch-pricing", branchId] });
  };

  useEffect(() => {
    if (branchQuery.data) setBranchForm(branchFormFromDetail(branchQuery.data));
  }, [branchQuery.data]);

  if (branchQuery.isPending) return <div className="text-sm text-[#6B7280]">Loading branch…</div>;
  if (branchQuery.isError || !branchQuery.data) return <div className="text-sm text-red-600">Unable to load branch.</div>;

  const branch = branchQuery.data;
  const rows = pricingQuery.data?.results ?? [];

  const saveRow = async (row: SuperAdminLabPricingRow) => {
    setError("");
    setSavingId(row.service_id);
    try {
      await updateBranchPricing(branchId, {
        service_id: row.service_id,
        selling_price: edit[`${row.service_id}-sell`] ?? row.selling_price,
        cost_price: edit[`${row.service_id}-cost`] ?? row.cost_price,
        report_delivery_hours: edit[`${row.service_id}-tat`] ?? row.report_delivery_hours,
        home_collection_supported:
          (edit[`${row.service_id}-home`] ?? (row.home_collection_supported ? "yes" : "no")) === "yes",
        is_available: (edit[`${row.service_id}-avail`] ?? (row.is_available === false ? "no" : "yes")) !== "no",
        valid_from: edit[`${row.service_id}-from`] ?? row.valid_from ?? undefined,
        valid_to: edit[`${row.service_id}-to`] ?? row.valid_to ?? undefined,
      });
      setMessage("Pricing saved.");
      refresh();
    } catch (err) {
      setError(labApiError(err));
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <Link href={`/super-admin-dashboard/labs/${branch.organization_id}/`} className="text-sm text-[#6B7280] hover:underline">
            Back to organisation
          </Link>
          <h1 className="text-2xl font-semibold text-[#111827]">{branch.branch_name}</h1>
          <p className="text-sm text-[#6B7280]">
            {branch.branch_code} · {branch.organization_name} · orders {branch.is_active_for_orders ? "on" : "off"}
          </p>
        </div>
        <LabReviewActions
          organisationId={branch.organization_id}
          branchId={branch.id}
          approvalStatus={branch.organization_status}
          orderReceiving={branch.is_active_for_orders}
          onChanged={refresh}
        />
      </div>

      <LabOperationsCard operations={branch.operations} />

      <SectionCard
        title="Branch address and operations"
        subtitle="Update address, hours, and collection settings. Activate and Deactivate stay separate and control order receiving."
      >
        {branchForm ? (
          <div className="grid gap-3 p-4 md:grid-cols-2">
            <Input
              placeholder="Address line 1"
              value={branchForm.address_line_1}
              onChange={(event) => setBranchForm({ ...branchForm, address_line_1: event.target.value })}
            />
            <Input
              placeholder="Address line 2"
              value={branchForm.address_line_2}
              onChange={(event) => setBranchForm({ ...branchForm, address_line_2: event.target.value })}
            />
            <Input
              placeholder="Landmark"
              value={branchForm.landmark}
              onChange={(event) => setBranchForm({ ...branchForm, landmark: event.target.value })}
            />
            <Input
              placeholder="City"
              value={branchForm.city}
              onChange={(event) => setBranchForm({ ...branchForm, city: event.target.value })}
            />
            <Input
              placeholder="State"
              value={branchForm.state}
              onChange={(event) => setBranchForm({ ...branchForm, state: event.target.value })}
            />
            <Input
              placeholder="Pincode"
              value={branchForm.pincode}
              onChange={(event) => setBranchForm({ ...branchForm, pincode: event.target.value })}
            />
            <Input
              placeholder="Country"
              value={branchForm.country}
              onChange={(event) => setBranchForm({ ...branchForm, country: event.target.value })}
            />
            <Input
              type="time"
              value={branchForm.opening_time}
              onChange={(event) => setBranchForm({ ...branchForm, opening_time: event.target.value })}
            />
            <Input
              type="time"
              value={branchForm.closing_time}
              onChange={(event) => setBranchForm({ ...branchForm, closing_time: event.target.value })}
            />
            <Input
              placeholder="Home collection radius km"
              value={branchForm.home_collection_radius_km}
              onChange={(event) => setBranchForm({ ...branchForm, home_collection_radius_km: event.target.value })}
            />
            <Input
              placeholder="Report delivery hours"
              value={branchForm.report_delivery_hours}
              onChange={(event) => setBranchForm({ ...branchForm, report_delivery_hours: event.target.value })}
            />
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={branchForm.home_collection_available}
                onChange={(event) => setBranchForm({ ...branchForm, home_collection_available: event.target.checked })}
              />
              Home collection
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={branchForm.walk_in_collection_available}
                onChange={(event) => setBranchForm({ ...branchForm, walk_in_collection_available: event.target.checked })}
              />
              Walk-in collection
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={branchForm.emergency_collection_available}
                onChange={(event) => setBranchForm({ ...branchForm, emergency_collection_available: event.target.checked })}
              />
              Emergency collection
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={branchForm.accepts_online_orders}
                onChange={(event) => setBranchForm({ ...branchForm, accepts_online_orders: event.target.checked })}
              />
              Accepts online orders
            </label>
            <div className="md:col-span-2">
              <Button
                disabled={savingBranch}
                onClick={async () => {
                  setError("");
                  setSavingBranch(true);
                  try {
                    await updateLabBranch(branchId, {
                      ...branchForm,
                      home_collection_radius_km: Number(branchForm.home_collection_radius_km),
                      report_delivery_hours: Number(branchForm.report_delivery_hours),
                    });
                    setMessage("Branch details saved.");
                    refresh();
                  } catch (err) {
                    setError(labApiError(err));
                  } finally {
                    setSavingBranch(false);
                  }
                }}
              >
                Save branch details
              </Button>
            </div>
          </div>
        ) : null}
      </SectionCard>

      <SectionCard
        title="Branch test pricing"
        subtitle="Full catalogue, including tests without a price. Search by test name, code, category, department, or sample type. Test offered is this branch’s per-test availability. Can receive new orders is routing eligibility."
      >
        <div className="grid gap-3 p-4 md:grid-cols-2">
          <Input
            placeholder="Search tests, category, department, or sample"
            value={pricingSearch}
            onChange={(event) => {
              setPricingSearch(event.target.value);
              setPricingPage(1);
            }}
          />
        </div>
        <div className="flex flex-wrap gap-2 px-4 pb-4">
          {["", "priced", "missing", "unavailable", "expired"].map((item) => (
            <Button
              key={item || "all"}
              size="sm"
              variant={statusFilter === item ? "default" : "outline"}
              onClick={() => {
                setStatusFilter(item);
                setPricingPage(1);
              }}
            >
              {item || "all"}
            </Button>
          ))}
        </div>
        {pricingQuery.isPending ? <div className="px-4 pb-2 text-sm text-[#6B7280]">Loading tests…</div> : null}
        {pricingQuery.isError ? (
          <div className="px-4 pb-2 text-sm text-red-600">{labApiError(pricingQuery.error)}</div>
        ) : null}
        {pricingQuery.data?.missing?.length ? (
          <div className="px-4 pb-2 text-sm text-[#6B7280]">{pricingQuery.data.missing.length} tests have no active price.</div>
        ) : null}
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
              <tr>
                <th className="px-4 py-3">Test</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Sample</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Selling</th>
                <th className="px-4 py-3">Cost</th>
                <th className="px-4 py-3">TAT hours</th>
                <th className="px-4 py-3">Home</th>
                <th className="px-4 py-3">Test offered</th>
                <th className="px-4 py-3">Valid from</th>
                <th className="px-4 py-3">Valid to</th>
                <th className="px-4 py-3">Save</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td className="px-4 py-3 text-[#6B7280]" colSpan={13}>
                    No tests match this search.
                  </td>
                </tr>
              ) : null}
              {rows.map((row) => (
                <tr key={row.service_id} className="border-t border-[#E5E7EB]">
                  <td className="px-4 py-3">
                    {row.service_name}
                    <div className="text-xs text-[#6B7280]">{row.service_code}</div>
                  </td>
                  <td className="px-4 py-3">{row.category_name || "—"}</td>
                  <td className="px-4 py-3">{row.lab_department || "—"}</td>
                  <td className="px-4 py-3">{row.sample_type || "—"}</td>
                  <td className="px-4 py-3">{row.status}</td>
                  <td className="px-4 py-3">
                    <Input
                      value={edit[`${row.service_id}-sell`] ?? row.selling_price ?? ""}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-sell`]: event.target.value }))}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <Input
                      value={edit[`${row.service_id}-cost`] ?? row.cost_price ?? ""}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-cost`]: event.target.value }))}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <Input
                      value={edit[`${row.service_id}-tat`] ?? (row.report_delivery_hours ?? "")}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-tat`]: event.target.value }))}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <select
                      className="rounded-md border px-2 py-1"
                      value={edit[`${row.service_id}-home`] ?? (row.home_collection_supported ? "yes" : "no")}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-home`]: event.target.value }))}
                    >
                      <option value="yes">Yes</option>
                      <option value="no">No</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      className="rounded-md border px-2 py-1"
                      value={edit[`${row.service_id}-avail`] ?? (row.is_available === false ? "no" : "yes")}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-avail`]: event.target.value }))}
                    >
                      <option value="yes">Yes</option>
                      <option value="no">No</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <Input
                      type="date"
                      value={edit[`${row.service_id}-from`] ?? row.valid_from ?? ""}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-from`]: event.target.value }))}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <Input
                      type="date"
                      value={edit[`${row.service_id}-to`] ?? row.valid_to ?? ""}
                      onChange={(event) => setEdit((current) => ({ ...current, [`${row.service_id}-to`]: event.target.value }))}
                    />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-2">
                      <Button size="sm" disabled={savingId === row.service_id} onClick={() => saveRow(row)}>
                        Save
                      </Button>
                      {row.pricing_id ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={async () => {
                            try {
                              const data = await fetchBranchPricingHistory(branchId, row.service_id);
                              setHistory({ serviceName: row.service_name, rows: data.results, events: data.events || [] });
                            } catch (err) {
                              setError(labApiError(err));
                            }
                          }}
                        >
                          History
                        </Button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-between p-4">
          <Button variant="outline" size="sm" disabled={pricingPage <= 1} onClick={() => setPricingPage((value) => value - 1)}>
            Previous
          </Button>
          <span className="text-sm text-[#6B7280]">
            Page {pricingPage} of {Math.max(1, Math.ceil((pricingQuery.data?.count ?? 0) / 50))}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={pricingPage >= Math.max(1, Math.ceil((pricingQuery.data?.count ?? 0) / 50))}
            onClick={() => setPricingPage((value) => value + 1)}
          >
            Next
          </Button>
        </div>
        {history ? (
          <div className="border-t border-[#E5E7EB] p-4 text-sm">
            <div className="mb-2 font-medium">Price history for {history.serviceName}</div>
            {history.rows.length === 0 ? (
              <div className="text-[#6B7280]">No pricing versions recorded.</div>
            ) : (
              <ul className="space-y-3">
                {history.rows.map((item) => (
                  <li key={item.id} className="rounded-md border border-[#E5E7EB] p-3">
                    <div>
                      {item.selling_price} / {item.cost_price || "—"} · {item.valid_from || "—"} to {item.valid_to || "open"} ·{" "}
                      {item.is_active ? "active" : "closed"} · {item.is_available ? "offered" : "not offered"}
                    </div>
                    <div className="text-xs text-[#6B7280]">
                      Created by {item.created_by || "—"} at {item.created_at || "—"}
                      {item.updated_by ? ` · Updated by ${item.updated_by} at ${item.updated_at || "—"}` : ""}
                    </div>
                    {item.changes?.length ? (
                      <ul className="mt-1 text-xs text-[#6B7280]">
                        {item.changes.map((change) => (
                          <li key={`${item.id}-${change.field}`}>{formatHistoryChange(change)}</li>
                        ))}
                      </ul>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
            {history.events.length ? (
              <div className="mt-4">
                <div className="mb-2 font-medium">Change log</div>
                <ul className="space-y-2">
                  {history.events.map((event) => (
                    <li key={event.id} className="text-xs text-[#6B7280]">
                      {event.actor || "Unknown"} · {event.at || "—"} · {event.remarks || "Pricing updated"}
                      {event.changes?.previous_is_available !== undefined
                        ? ` · offered ${String(event.changes.previous_is_available)} → ${String(event.changes.new_is_available)}`
                        : ""}
                      {event.changes?.previous_report_delivery_hours !== undefined
                        ? ` · TAT ${String(event.changes.previous_report_delivery_hours)} → ${String(event.changes.new_report_delivery_hours)}`
                        : ""}
                      {event.changes?.previous_home_collection_supported !== undefined
                        ? ` · home ${String(event.changes.previous_home_collection_supported)} → ${String(event.changes.new_home_collection_supported)}`
                        : ""}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        ) : null}
      </SectionCard>

      <SectionCard
        title="Excel pricing"
        subtitle={`Download the template for ${branch.branch_code}, preview an .xlsx or .csv file, then confirm import.`}
      >
        <div className="space-y-3 p-4">
          <div className="text-sm text-[#6B7280]">
            Selected branch: {branch.organization_name} / {branch.branch_name} ({branch.branch_code})
          </div>
          <Button
            variant="outline"
            onClick={async () => {
              setError("");
              try {
                const blob = await downloadBranchPricingTemplate(branchId);
                const url = URL.createObjectURL(blob);
                const link = document.createElement("a");
                link.href = url;
                link.download = `${branch.branch_code}-pricing.xlsx`;
                link.click();
              } catch (err) {
                setError(await labBlobApiError(err));
              }
            }}
          >
            Download template
          </Button>
          <Input
            type="file"
            accept=".xlsx,.csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
          />
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              disabled={!file || importing}
              onClick={async () => {
                if (!file) return;
                setError("");
                try {
                  setPreview(await previewBranchPricingImport(branchId, file));
                } catch (err) {
                  setError(await labBlobApiError(err));
                }
              }}
            >
              Preview import
            </Button>
            <Button
              disabled={!file || !preview?.ok || importing}
              onClick={async () => {
                if (!file || !preview?.ok) return;
                setImporting(true);
                setError("");
                try {
                  await confirmBranchPricingImport(branchId, file, preview.file_hash);
                  setMessage("Import completed.");
                  setPreview(null);
                  refresh();
                } catch (err) {
                  setError(await labBlobApiError(err));
                } finally {
                  setImporting(false);
                }
              }}
            >
              Confirm import
            </Button>
          </div>
          {preview ? (
            <div className="text-sm text-[#6B7280]">
              Created {preview.created}, updated {preview.updated}, unchanged {preview.unchanged}, skipped {preview.skipped},
              deactivated {preview.deactivated}, failed {preview.failed}
              {preview.errors?.length ? <div className="text-red-600">{preview.errors.join(" ")}</div> : null}
            </div>
          ) : null}
        </div>
      </SectionCard>

      <SectionCard title="Check readiness" subtitle="Validate pincode, tests, and collection mode. This does not activate the branch.">
        <div className="grid gap-3 p-4 md:grid-cols-3">
          <Input placeholder="Pincode" value={pincode} onChange={(event) => setPincode(event.target.value)} />
          <Input placeholder="Test codes, comma separated" value={tests} onChange={(event) => setTests(event.target.value)} />
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={home} onChange={(event) => setHome(event.target.checked)} />
            Home collection
          </label>
        </div>
        <div className="px-4 pb-4">
          <Button
            onClick={async () => {
              setError("");
              try {
                const result = await checkBranchReadiness(branchId, {
                  pincode,
                  tests,
                  home_collection: home,
                  city: branch.address?.city,
                });
                setReadiness(result);
                refresh();
              } catch (err) {
                setReadiness({
                  ready: false,
                  complete: false,
                  failure_codes: ["VALIDATION_INCOMPLETE"],
                  checks: {},
                  sections: {},
                  error: labApiError(err),
                });
              }
            }}
          >
            Check readiness
          </Button>
        </div>
        {readiness ? (
          <div className="px-4 pb-4 text-sm">
            <div className={readiness.ready && readiness.complete ? "text-green-700" : "text-red-600"}>
              {readiness.ready && readiness.complete ? "Ready for the selected tests" : "Not ready"}
            </div>
            {readiness.error ? <div>{readiness.error}</div> : null}
            {readiness.failure_codes?.length ? <div>Failure codes: {readiness.failure_codes.join(", ")}</div> : null}
            {readiness.checks && Object.keys(readiness.checks).length ? (
              <ul className="mt-2 space-y-1">
                {Object.entries(readiness.checks).map(([name, passed]) => (
                  <li key={name}>
                    {name}: {passed ? "passed" : "failed"}
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        ) : null}
      </SectionCard>

      {error ? <div className="text-sm text-red-600">{error}</div> : null}
      {message ? <div className="text-sm text-green-700">{message}</div> : null}
    </div>
  );
}
