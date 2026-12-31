---
owner: patient_account-team
module: patient_account
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: draft
---

# Architecture Decisions — patient_account

See [shared_docs](../../shared_docs/) for cross-app registries.

## ADR-001: Original patient acquisition stays on the first account create

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Self-register left `created_by` empty, and helpdesk creates were stored as doctor. Super Admin growth reporting needs the original creator. |
| Decision | New self-register writes `created_by` and `onboarding_source=self`. Doctor create writes `doctor`. Helpdesk create writes `clinic`. Schema fallbacks that drop attribution are removed. Later profile adds do not overwrite those fields. Existing rows are not rewritten. |
| Alternatives | Re-attribute from later consultations; keep helpdesk creates tagged as doctor. |
| Consequences | Super Admin can infer source from `created_by` even for older helpdesk rows tagged `doctor`. |
| References | [SUPER_ADMIN_PATIENT_GROWTH_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_PATIENT_GROWTH_PLAN.md) |
