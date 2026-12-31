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

## ADR-L007: Accept requires patient confirmation of the collected amount

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-28 |
| Context | The drawer showed per-test selling prices only after expand, and Accept did not record that the patient agreed to pay |
| Decision | Assignment detail returns payment lines from `DiagnosticOrderItem.price_snapshot`. Each line and the order total show display MRP at +15%, display discount as MRP minus collected amount, then collected amount. Orders created without a branch snapshot the assigned branch quote when routing assigns the lab. Pending labs PATCH `patient_agreed_to_booking`. Accept requires that confirmation and a matching `patient_agreed_amount`. Display discount is not written to `DiagnosticOrder.discount_amount` |
| Alternatives | Let the lab quote a custom amount; persist the 15% display discount on the order (rejected) |
| Consequences | Lab admin collects only the summed selling total. One test or many tests on the same order both show per-line and total amounts. Reject remains available without confirmation |
| References | `docs/backend/Hospital-Management-API/LAB_ORDER_PAYMENT_DETAILS_PLAN.md` |

## ADR-L008: Monthly Revenue leads with business generated

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-28 |
| Context | Lab owners need a monthly view of what they can earn, separate from the daily operational dashboard |
| Decision | Monthly Revenue is `/lab-dashboard/owner/`. The primary figure is business generated from `DiagnosticOrderItem.price_snapshot` for completed billable work. Lab payout and platform fee are supporting figures on the same items. Month and year are selected separately in Asia/Kolkata. `collected_amount` stays null |
| Alternatives | Put the figures on the operational Dashboard; treat selling price as cash collected (rejected) |
| Consequences | A previous month can change if an order received that month is completed later. No new models |
| References | `docs/frontend/Hospital-Web-UI/MONTHLY_REVENUE.md` |

## ADR-L009: Branch test prices keep history through inactive versions

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Super Admin and workbook import need previous selling and cost prices after a change |
| Decision | Keep one active `BranchServicePricing` row per branch and test. A selling or cost change closes the current row and creates a new active version. `is_available=False` hides the current row and does not delete it |
| Alternatives | Overwrite the active row in place; add a separate pricing history table |
| Consequences | Confirmed order snapshots stay unchanged. Import `No` deactivates availability only |
| References | `docs/backend/Hospital-Management-API/SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md` |
