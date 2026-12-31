"use client";

import { SuperAdminAccessMessage } from "@/components/superadmin/SuperAdminAccessMessage";
import { SectionCard } from "@/components/labs/premium/SectionCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  fetchSuperAdminClinicAcquisition,
  fetchSuperAdminDoctorAcquisition,
  fetchSuperAdminPatientGeography,
  fetchSuperAdminPatientOverview,
  fetchSuperAdminPatients,
  type SuperAdminClinicAcquisitionRow,
  type SuperAdminDoctorAcquisitionRow,
  type SuperAdminPatientRow,
} from "@/lib/superadmin/patients";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import axios from "axios";
import Link from "next/link";
import { useMemo, useState } from "react";

type PatientTab = "overview" | "directory" | "geography" | "doctors" | "clinics";

const TABS: Array<{ id: PatientTab; label: string }> = [
  { id: "overview", label: "Overview" },
  { id: "directory", label: "Directory" },
  { id: "geography", label: "City and Pincode" },
  { id: "doctors", label: "Doctor acquisition" },
  { id: "clinics", label: "Clinic acquisition" },
];

function isForbidden(error: unknown) {
  return axios.isAxiosError(error) && error.response?.status === 403;
}

export function SuperAdminPatientsPage() {
  const [tab, setTab] = useState<PatientTab>("overview");
  const [search, setSearch] = useState("");
  const [city, setCity] = useState("");
  const [pincode, setPincode] = useState("");
  const [source, setSource] = useState("");
  const [active, setActive] = useState("");
  const [page, setPage] = useState(1);

  const overviewQuery = useQuery({
    queryKey: ["super-admin-patients-overview"],
    queryFn: fetchSuperAdminPatientOverview,
    retry: false,
  });
  const directoryQuery = useQuery({
    queryKey: ["super-admin-patients", search, city, pincode, source, active, page],
    queryFn: () =>
      fetchSuperAdminPatients({
        search: search || undefined,
        city: city || undefined,
        pincode: pincode || undefined,
        source: source || undefined,
        active: active || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "directory",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const geographyQuery = useQuery({
    queryKey: ["super-admin-patients-geography", city, pincode],
    queryFn: () =>
      fetchSuperAdminPatientGeography({
        city: city || undefined,
        pincode: pincode || undefined,
      }),
    enabled: tab === "geography",
    retry: false,
  });
  const doctorQuery = useQuery({
    queryKey: ["super-admin-patients-doctors", search, page],
    queryFn: () => fetchSuperAdminDoctorAcquisition({ search: search || undefined, page, page_size: 20 }),
    enabled: tab === "doctors",
    retry: false,
    placeholderData: keepPreviousData,
  });
  const clinicQuery = useQuery({
    queryKey: ["super-admin-patients-clinics", search, city, page],
    queryFn: () =>
      fetchSuperAdminClinicAcquisition({
        search: search || undefined,
        city: city || undefined,
        page,
        page_size: 20,
      }),
    enabled: tab === "clinics",
    retry: false,
    placeholderData: keepPreviousData,
  });

  const overview = overviewQuery.data;
  const countCards = useMemo(
    () => [
      { label: "Patient accounts", value: overview?.total_accounts ?? 0 },
      { label: "Family profiles", value: overview?.family_profiles ?? 0 },
      { label: "Added by doctors", value: overview?.added_by_doctors ?? 0 },
      { label: "Clinic staff added", value: overview?.clinic_staff_added ?? 0 },
      { label: "Self-registered", value: overview?.self_registered ?? 0 },
      { label: "Unknown source", value: overview?.unknown_source ?? 0 },
    ],
    [overview],
  );

  const selectTab = (next: PatientTab) => {
    setTab(next);
    setPage(1);
  };

  if (overviewQuery.isError && isForbidden(overviewQuery.error)) {
    return <SuperAdminAccessMessage kind="not_authorized" title="Patient" />;
  }

  const directoryPages = Math.max(1, Math.ceil((directoryQuery.data?.count ?? 0) / 20));
  const doctorPages = Math.max(1, Math.ceil((doctorQuery.data?.count ?? 0) / 20));
  const clinicPages = Math.max(1, Math.ceil((clinicQuery.data?.count ?? 0) / 20));

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-[#111827]">Patient</h1>
        <p className="text-sm text-[#6B7280]">
          Registered patient accounts, original acquisition, and city or pincode growth. Clinical records stay hidden.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <Button key={item.id} variant={tab === item.id ? "default" : "outline"} size="sm" onClick={() => selectTab(item.id)}>
            {item.label}
          </Button>
        ))}
      </div>

      {tab === "overview" ? (
        <>
          {overviewQuery.isPending ? (
            <div className="text-sm text-[#6B7280]">Loading patient overview…</div>
          ) : overviewQuery.isError ? (
            <div className="text-sm text-red-600">Unable to load patient overview.</div>
          ) : (
            <>
              <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-6">
                {countCards.map((card) => (
                  <div key={card.label} className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                    <div className="text-xs uppercase tracking-wide text-[#6B7280]">{card.label}</div>
                    <div className="mt-1 text-2xl font-semibold text-[#111827]">{card.value}</div>
                  </div>
                ))}
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                  <div className="text-xs uppercase tracking-wide text-[#6B7280]">Active accounts</div>
                  <div className="mt-1 text-2xl font-semibold text-[#111827]">{overview?.active ?? 0}</div>
                </div>
                <div className="rounded-2xl border border-[#E5E7EB] bg-white p-4">
                  <div className="text-xs uppercase tracking-wide text-[#6B7280]">Inactive accounts</div>
                  <div className="mt-1 text-2xl font-semibold text-[#111827]">{overview?.inactive ?? 0}</div>
                </div>
              </div>
              <SectionCard title="Top cities" subtitle="Share of unique patient accounts by verified city.">
                {(overview?.top_cities ?? []).length === 0 ? (
                  <div className="p-4 text-sm text-[#6B7280]">No city data yet.</div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-sm">
                      <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                        <tr>
                          <th className="px-4 py-3">City</th>
                          <th className="px-4 py-3">Accounts</th>
                          <th className="px-4 py-3">Share</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(overview?.top_cities ?? []).map((row) => (
                          <tr key={row.city} className="border-t border-[#E5E7EB]">
                            <td className="px-4 py-3">{row.city}</td>
                            <td className="px-4 py-3">{row.count}</td>
                            <td className="px-4 py-3">{row.share}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </SectionCard>
            </>
          )}
        </>
      ) : null}

      {tab === "directory" ? (
        <SectionCard title="Patient directory" subtitle="Search by patient ID, name, mobile, city, pincode, or registration date.">
          <div className="grid gap-3 p-4 md:grid-cols-5">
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
            <select
              className="h-10 rounded-md border border-[#E5E7EB] px-3 text-sm"
              value={source}
              onChange={(e) => {
                setSource(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All sources</option>
              <option value="doctor">Added by doctors</option>
              <option value="clinic">Clinic staff added</option>
              <option value="self">Self-registered</option>
              <option value="unknown">Unknown</option>
            </select>
            <select
              className="h-10 rounded-md border border-[#E5E7EB] px-3 text-sm"
              value={active}
              onChange={(e) => {
                setActive(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>
          </div>
          {directoryQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading patients…</div>
          ) : directoryQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load patients.</div>
          ) : (directoryQuery.data?.results ?? []).length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No patient accounts match this view.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Patient</th>
                    <th className="px-4 py-3">Patient ID</th>
                    <th className="px-4 py-3">Mobile</th>
                    <th className="px-4 py-3">City</th>
                    <th className="px-4 py-3">Pincode</th>
                    <th className="px-4 py-3">Source</th>
                    <th className="px-4 py-3">Creator</th>
                    <th className="px-4 py-3">Registered</th>
                    <th className="px-4 py-3">Profiles</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(directoryQuery.data?.results ?? []).map((row: SuperAdminPatientRow) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link className="font-medium text-[#111827] hover:underline" href={`/super-admin-dashboard/patients/${row.id}/`}>
                          {row.name || "Unnamed patient"}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{row.public_id || "—"}</td>
                      <td className="px-4 py-3">{row.mobile || "—"}</td>
                      <td className="px-4 py-3">{row.city || "—"}</td>
                      <td className="px-4 py-3">{row.pincode || "—"}</td>
                      <td className="px-4 py-3">{row.source_label}</td>
                      <td className="px-4 py-3">{row.creator_name || "—"}</td>
                      <td className="px-4 py-3">{row.created_at ? row.created_at.slice(0, 10) : "—"}</td>
                      <td className="px-4 py-3">{row.profile_count}</td>
                      <td className="px-4 py-3">{row.is_active ? "Active" : "Inactive"}</td>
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
              Page {page} of {directoryPages}
            </span>
            <Button variant="outline" size="sm" disabled={page >= directoryPages} onClick={() => setPage((value) => value + 1)}>
              Next
            </Button>
          </div>
        </SectionCard>
      ) : null}

      {tab === "geography" ? (
        <SectionCard title="City and pincode" subtitle="Verified state, city, and pincode only. Street text is not used as locality.">
          <div className="grid gap-3 p-4 md:grid-cols-2">
            <Input placeholder="City" value={city} onChange={(e) => setCity(e.target.value)} />
            <Input placeholder="Pincode" value={pincode} onChange={(e) => setPincode(e.target.value)} />
          </div>
          {geographyQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading geography…</div>
          ) : geographyQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load geography.</div>
          ) : (
            <div className="space-y-6 p-4">
              {[
                { title: "States", header: "State", rows: geographyQuery.data?.states ?? [], key: "state" as const },
                { title: "Cities", header: "City", rows: geographyQuery.data?.cities ?? [], key: "city" as const },
                { title: "Pincodes", header: "Pincode", rows: geographyQuery.data?.pincodes ?? [], key: "pincode" as const },
              ].map((section) => (
                <div key={section.title}>
                  <h2 className="mb-2 text-sm font-semibold text-[#111827]">{section.title}</h2>
                  {section.rows.length === 0 ? (
                    <div className="text-sm text-[#6B7280]">No {section.title.toLowerCase()} to show.</div>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="min-w-full text-sm">
                        <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                          <tr>
                            <th className="px-4 py-3">{section.header}</th>
                            <th className="px-4 py-3">Accounts</th>
                            <th className="px-4 py-3">Doctors</th>
                            <th className="px-4 py-3">Clinic staff</th>
                            <th className="px-4 py-3">Self</th>
                            <th className="px-4 py-3">Unknown</th>
                          </tr>
                        </thead>
                        <tbody>
                          {section.rows.map((row) => (
                            <tr key={`${row.state}-${row.city || ""}-${row.pincode || ""}`} className="border-t border-[#E5E7EB]">
                              <td className="px-4 py-3">{row[section.key] || "Unknown"}</td>
                              <td className="px-4 py-3">{row.count}</td>
                              <td className="px-4 py-3">{row.doctor}</td>
                              <td className="px-4 py-3">{row.clinic}</td>
                              <td className="px-4 py-3">{row.self}</td>
                              <td className="px-4 py-3">{row.unknown}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      ) : null}

      {tab === "doctors" ? (
        <SectionCard title="Doctor acquisition" subtitle="Counts unique patient accounts originally created by each doctor.">
          <div className="p-4">
            <Input
              placeholder="Search doctor, specialty, clinic, or city"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          {doctorQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading doctor acquisition…</div>
          ) : doctorQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load doctor acquisition.</div>
          ) : (doctorQuery.data?.results ?? []).length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No doctor-acquired patient accounts yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Doctor</th>
                    <th className="px-4 py-3">Specialty</th>
                    <th className="px-4 py-3">Clinic</th>
                    <th className="px-4 py-3">City</th>
                    <th className="px-4 py-3">Total added</th>
                    <th className="px-4 py-3">This month</th>
                    <th className="px-4 py-3">Last 7 days</th>
                    <th className="px-4 py-3">Active</th>
                    <th className="px-4 py-3">Inactive</th>
                  </tr>
                </thead>
                <tbody>
                  {(doctorQuery.data?.results ?? []).map((row: SuperAdminDoctorAcquisitionRow) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">
                        <Link
                          className="font-medium text-[#111827] hover:underline"
                          href={`/super-admin-dashboard/patients/doctors/${row.id}/`}
                        >
                          {row.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{row.specialty}</td>
                      <td className="px-4 py-3">{row.clinic_affiliation}</td>
                      <td className="px-4 py-3">{row.city || "—"}</td>
                      <td className="px-4 py-3">{row.total_added}</td>
                      <td className="px-4 py-3">{row.this_month}</td>
                      <td className="px-4 py-3">{row.last_7_days}</td>
                      <td className="px-4 py-3">{row.active}</td>
                      <td className="px-4 py-3">{row.inactive}</td>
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
              Page {page} of {doctorPages}
            </span>
            <Button variant="outline" size="sm" disabled={page >= doctorPages} onClick={() => setPage((value) => value + 1)}>
              Next
            </Button>
          </div>
        </SectionCard>
      ) : null}

      {tab === "clinics" ? (
        <SectionCard
          title="Clinic acquisition"
          subtitle="Clinic-staff registrations stay separate from doctor-created patients mapped to a single clinic."
        >
          <div className="grid gap-3 p-4 md:grid-cols-2">
            <Input
              placeholder="Search clinic or city"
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
          </div>
          {clinicQuery.isPending ? (
            <div className="p-4 text-sm text-[#6B7280]">Loading clinic acquisition…</div>
          ) : clinicQuery.isError ? (
            <div className="p-4 text-sm text-red-600">Unable to load clinic acquisition.</div>
          ) : (clinicQuery.data?.results ?? []).length === 0 ? (
            <div className="p-4 text-sm text-[#6B7280]">No clinic-associated patient accounts yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-[#F9FAFB] text-left text-[#6B7280]">
                  <tr>
                    <th className="px-4 py-3">Clinic</th>
                    <th className="px-4 py-3">City</th>
                    <th className="px-4 py-3">Clinic staff added</th>
                    <th className="px-4 py-3">Doctor mapped</th>
                    <th className="px-4 py-3">Total associated</th>
                  </tr>
                </thead>
                <tbody>
                  {(clinicQuery.data?.results ?? []).map((row: SuperAdminClinicAcquisitionRow) => (
                    <tr key={row.id} className="border-t border-[#E5E7EB]">
                      <td className="px-4 py-3">{row.name}</td>
                      <td className="px-4 py-3">{row.city || "—"}</td>
                      <td className="px-4 py-3">{row.clinic_staff_added}</td>
                      <td className="px-4 py-3">{row.doctor_mapped}</td>
                      <td className="px-4 py-3">{row.total_associated}</td>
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
              Page {page} of {clinicPages}
            </span>
            <Button variant="outline" size="sm" disabled={page >= clinicPages} onClick={() => setPage((value) => value + 1)}>
              Next
            </Button>
          </div>
        </SectionCard>
      ) : null}
    </div>
  );
}
