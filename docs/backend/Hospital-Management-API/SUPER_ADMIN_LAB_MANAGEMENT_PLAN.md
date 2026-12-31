# Super Admin Lab Management

Lab approval, order receiving, branch pricing, and readiness stay separate.

## Locked statuses

- Approval: `LabOrganization.registration_status`
- Verification and onboarding: `is_verified`, `onboarding_completed`
- Order receiving: organisation and branch `is_active_for_orders`
- Test availability: `BranchServicePricing.is_available`

Approving a lab does not enable order receiving. Readiness of one selected test does not activate a branch.

## Pricing

- Individual tests only, branch-wise
- Missing workbook rows leave existing prices untouched
- Blank availability does not change existing availability
- `Yes` creates or updates as available
- `No` sets `is_available=False` and keeps the pricing row
- Selling or cost changes close the current active row and create a new version
- Portal import accepts the branch XLSX template or a CSV with `service_code` and `selling_price`

## APIs

Super Admin lab APIs live under `/api/superadmin/labs/`.
