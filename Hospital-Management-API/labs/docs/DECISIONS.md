---
owner: labs-team
module: labs
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: approved
---

# Architecture Decisions — labs

## ADR-L001: ACCEPT ≠ sample collected

| Field | Value |
|---|---|
| Status | Accepted |
| Context | Operators confused assignment accept with fulfillment complete |
| Decision | ACCEPT only means lab agrees to handle order; logistics rows stay PENDING |
| References | Former `HOME_ORDER_ACCEPTANCE_WORKFLOW.md` |

## ADR-L002: Separate logistics vs execution layers

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | `LabCollectionRequest` / `LabVisitAppointment` vs `LabOrderTestExecution` |
| Consequences | Test executions provisioned after logistics milestone |

## ADR-L003: Workflow services own all status changes

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Views call `collection_workflow`, `visit_workflow`, `workflow_transitions` only |

## ADR-L004: Lab order Type follows ALL-items home eligibility

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-28 |
| Context | Mixed home + visit orders appeared as Home, and every investigation copied the order-level flag |
| Decision | List/detail Type maps stored `sample_collection_mode`. Each test row uses that test’s own home eligibility. Accept creates a visit appointment when mode is `lab` |
| Alternatives | Keep order-level flag on every test (rejected) |
| Consequences | Mixed orders show Visit; ANA-style home tests can still show Eligible beside visit-only tests |
| References | `docs/backend/Hospital-Management-API/MIXED_COLLECTION_TYPE_FIX_PLAN.md`; diagnostics_engine ADR-006 |

## ADR-L005: Booking address uses PatientAddress plus order snapshot

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-28 |
| Context | Lab order drawers hid address until a home collection snapshot existed, and pending orders often had no `PatientAddress` |
| Decision | Reuse `PatientAddress` for the account address book. Store the chosen booking copy on `DiagnosticOrder.operational_metadata.booking_address`. Pending labs may PATCH that booking address. Home Accept copies the booking snapshot into `LabCollectionRequest.address_snapshot` |
| Alternatives | New address table; write only at Accept (rejected) |
| Consequences | Drawer can add/select Home/Work/Other addresses before Accept. Add address prefills city/state/pincode from booking, clinic, then lab. Accepted collection snapshots stay immutable |
| References | `docs/integration/LAB_ORDER_BOOKING_ADDRESS_PLAN.md` |

## ADR-L006: Preferred slot is recorded on the call before or after Accept

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-28 |
| Context | Pending drawers showed Preferred slot as `—` because collection/visit rows are created only at Accept. Lab admin captures date and slot on the phone call |
| Decision | Store the preference on `DiagnosticOrder.operational_metadata.booking_slot`. Allow PATCH and DELETE while assignment is `PENDING` or `ACCEPTED`. Accept copies the saved preference into `LabCollectionRequest` or `LabVisitAppointment`. Accepted home edits update preferred fields and leave confirmed fields unchanged |
| Alternatives | Require slot before Accept; create logistics rows at order create (rejected) |
| Consequences | Drawer can show and edit preferred slot during the call. Slot remains optional before Accept |
| References | `docs/frontend/Hospital-Web-UI/LAB_ORDER_PREFERRED_SLOT.md` |
