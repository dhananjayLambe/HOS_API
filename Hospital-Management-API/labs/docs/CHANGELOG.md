---
owner: labs-team
module: labs
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# Changelog — labs

## 2026-12-31

- Lab compliance files stay under `labs/organizations/<organization_id>/documents/` so Super Admin can preview them from the media path
- Super Admin can approve labs, manage branch test pricing, import XLSX workbooks, and run readiness checks
- Pricing import treats explicit `No` as unavailable and keeps the pricing row
- Selling or cost price changes create a new active `BranchServicePricing` version

## 2026-12-28

- Lab orders list/detail expose per-test home eligibility (ADR-L004)
- Mixed home + visit orders present as Visit
- Lab order drawer can add/select booking address from `PatientAddress` (ADR-L005)
- Pending assignment detail accepts `PATCH` to write the booking address
- Add address prefills city, state, and pincode from clinic defaults when no booking address exists
- Pending orders can delete a mistaken saved booking address
- Lab order list/detail rows include `clinic_phone` for the Doctor drawer
- Lab order `tests[]` include category, selling price, and TAT for the drawer Tests cards
- Lab order drawer can add or edit preferred date/slot while the assignment is pending or accepted (ADR-L006)
- Preferred slot PATCH updates a saved window; DELETE clears a mistaken slot on pending or accepted orders
- Lab order detail returns payment lines, collected amount, display MRP, and display discount (ADR-L007)
- Payment lines and order totals show MRP, discount amount, then collected amount for one or many tests
- Accept requires patient confirmation of the collected amount
- Monthly Revenue is a separate lab menu page. Business generated is the primary figure for completed billable work (ADR-L008)

## 2026-06-27

- Documentation First v2: `labs/docs/` standard structure
- Migrated `documents/` architecture into WORKFLOWS, SERVICES, BUSINESS_FLOW
- Added sequence diagrams for assignment and home collection
