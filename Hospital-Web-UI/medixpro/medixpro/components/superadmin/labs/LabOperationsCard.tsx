"use client";

import { SectionCard } from "@/components/labs/premium/SectionCard";
import type { SuperAdminLabOperations } from "@/lib/superadmin/labs";

export function LabOperationsCard({ operations }: { operations: SuperAdminLabOperations }) {
  const lastReady = operations.last_readiness;
  return (
    <SectionCard
      title="Operational readiness"
      subtitle="Can receive new orders is branch and organisation routing eligibility. Unavailable tests are priced tests that this branch does not currently offer."
    >
      <dl className="grid grid-cols-2 gap-2 p-4 text-sm md:grid-cols-4">
        <dt className="text-[#6B7280]">Catalogue tests</dt>
        <dd>{operations.catalogue_total}</dd>
        <dt className="text-[#6B7280]">Active pricing</dt>
        <dd>{operations.priced_active}</dd>
        <dt className="text-[#6B7280]">Missing pricing</dt>
        <dd>{operations.unpriced}</dd>
        <dt className="text-[#6B7280]">Unavailable tests</dt>
        <dd>{operations.unavailable}</dd>
        <dt className="text-[#6B7280]">Expired pricing</dt>
        <dd>{operations.expired}</dd>
        <dt className="text-[#6B7280]">Can receive new orders</dt>
        <dd>{operations.can_receive_new_orders ? "Yes" : "No"}</dd>
        <dt className="text-[#6B7280]">Last pricing import</dt>
        <dd>{operations.last_pricing_import_at || "No import recorded"}</dd>
        <dt className="text-[#6B7280]">Last readiness</dt>
        <dd>
          {lastReady
            ? `${lastReady.state_after || lastReady.remarks || "recorded"} · ${lastReady.at || ""}`
            : "No validation recorded"}
        </dd>
      </dl>
    </SectionCard>
  );
}
