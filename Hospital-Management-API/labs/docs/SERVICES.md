---
owner: labs-team
module: labs
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: approved
---

# Services — labs

## workflow_transitions.py

| Method | Role |
|---|---|
| `accept_assignment()` | ACCEPT assignment; create home collection or visit appointment from stored order mode |
| Reject/cancel transitions | Assignment terminal states |

**Transaction:** `@transaction.atomic` — assignment + logistics creation.

## lab_order_booking_address.py

Pending assignment address writes: create/select/update/delete `PatientAddress`, persist `operational_metadata.booking_address`. Delete clears the booking snapshot when it pointed at the removed address. Collection provisioning reads that snapshot first, then `PatientAddress`. Assignment detail also returns `address_defaults` for Add address: booking locality, else clinic city/state/pincode, else lab city/state plus a single home-collection service pincode.

## lab_owner_metrics.py

Single calculation for Monthly Revenue. Asia/Kolkata month bounds use `LabOrderAssignment.assigned_at` and `lab_branch`. A standalone test is billable when `get_active_report_for_line()` is ready or delivered. A package is billed once when every non-cancelled child line is billable. Lab payout, selling price, and platform fee come from the order snapshots on those items. Rejected and cancelled work stays visible with zero earnings. `collected_amount` stays null.

## lab_order_booking_slot.py

Pending or accepted assignment slot writes: persist `operational_metadata.booking_slot` (`preferred_date`, `preferred_slot`). PATCH adds or updates the preference. DELETE clears the booking snapshot and empties the logistics preferred/appointment slot without changing home `confirmed_*`. Accept copies that preference through `preferred_slot_from_order`. After Accept, home writes update collection `preferred_date` / `preferred_slot` without changing `confirmed_*`; visit writes update `appointment_date` / `appointment_slot`. Supported windows: `8 AM - 10 AM`, `10 AM - 12 PM`, `12 PM - 2 PM`, `2 PM - 4 PM`, `4 PM - 6 PM`, `Flexible`. Past dates are rejected. Slot is not required before Accept.

## collection_workflow.py

Enforces `ALLOWED_TRANSITIONS` for `CollectionStatus`. Views must call service methods only.

## visit_workflow.py

Branch visit: confirm, reschedule, check-in, complete, no-show. Provisions executions at check-in via `test_execution_provisioning`.

## test_execution_provisioning

Creates `LabOrderTestExecution` per test line after logistics milestone. See former `TEST_EXECUTION_PROVISIONING_ARCHITECTURE.md`.

## Pricing services

`api/services/pricing_catalog_list_service.py` — branch catalog for diagnostics quotes.

## Dependencies

- diagnostics_engine: order, test lines, routing
- patient_account: patient contact for collection

## Retry

- Stale assignment auto-reject: `auto_reject_stale_lab_assignments` management command
