---
owner: labs-team
module: labs
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: approved
---

# Validations — labs

| Validation | Reason |
|---|---|
| Assignment accept only from `PENDING` | Workflow integrity |
| Booking address PATCH/DELETE only while assignment is `PENDING` | Do not rewrite accepted collection snapshots |
| Booking slot PATCH/DELETE only while assignment is `PENDING` or `ACCEPTED` | Admin records the call preference; later logistics statuses stay locked |
| Booking slot date is today or later; slot is a supported window | Matches drawer Today/Tomorrow and time-window buttons |
| Monthly Revenue `month` is `YYYY-MM`; `branch_id` is an accessible branch or `all` for the primary admin | Prevents cross-branch leakage |
| Booking address type is `home` / `work` / `other`; omitted type saves `home` | Matches `PatientAddress` |
| Collection/visit transitions via service only | No direct status mutation |
| Branch pricing `is_available` for quotes | STRICT catalog (diagnostics_engine) |
| Pincode in `BranchServiceArea` | Geographic eligibility |
| Home collection assign requires phlebotomist | Field ops |
| Visit check-in before complete | Patient presence |

## Reject reasons

Lab may reject assignment when capacity, geography, or catalog mismatch — triggers re-routing in diagnostics_engine.

## File uploads

Report files uploaded via diagnostics_engine `report_id` endpoints, not assignment `task_id` (INV-007).
