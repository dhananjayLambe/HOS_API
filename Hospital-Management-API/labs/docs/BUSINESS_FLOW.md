---
owner: labs-team
module: labs
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: approved
---

# Business Flow — labs

## Why this module exists

Fulfillment layer for diagnostic orders: lab network, pricing at branch level, assignment acceptance, sample collection (home or branch), test execution, and coordination with report upload in diagnostics_engine.

## Actors

| Actor | Role |
|---|---|
| Lab operator | Accept/reject assignments, manage collection/visits |
| Phlebotomist | Home collection |
| Patient | Branch visit check-in |
| System | Provisioning executions after logistics milestones |

## Three layers after assignment ACCEPT

| Layer | Model | Question |
|---|---|---|
| Ownership | `LabOrderAssignment` | Which lab owns the order? |
| Logistics (home) | `LabCollectionRequest` | How is sample collected at home? |
| Logistics (visit) | `LabVisitAppointment` | When does patient visit branch? |
| Execution | `LabOrderTestExecution` | Per-test medical lifecycle |

**ACCEPT means:** lab agrees to handle the order — not sample collected, not processing, not report ready.

## Entry points

- Routing creates `LabOrderAssignment` (from diagnostics_engine)
- Lab API: accept/reject assignment
- Accept requires patient confirmation of the collected selling amount
- Collection/visit scheduling and completion

## Exit points

- All executions `completed` or terminal cancel/reject
- Reports uploaded via diagnostics_engine APIs

Migrated from `documents/HOME_ORDER_ACCEPTANCE_WORKFLOW.md`.

## Edge cases

- Home OR branch visit — not both for same fulfillment path
- Mixed home + visit orders are Visit; Accept creates `LabVisitAppointment`
- Investigation rows show each test’s own home eligibility, not the order-level Type
- Pending orders can set a booking address (`PatientAddress` + `operational_metadata.booking_address`) before Accept
- Pending or accepted orders can set preferred date/slot (`operational_metadata.booking_slot`); Accept copies that preference into collection or visit logistics
- Add address prefills city/state/pincode from booking, then referring clinic, then lab fallback; street stays empty and fields remain editable
- Pending orders can delete a mistaken saved address; accepted collection snapshots stay unchanged
- Monthly Revenue is a separate page. The primary figure is business generated from completed billable snapshots, not cash collected. Lab payout stays a supporting figure
- Collection/visit rows stay `PENDING` after accept until field ops complete
- Test executions provisioned after logistics milestone (check-in / collected)
