---
owner: labs-team
module: labs
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# API Reference — labs

Base: `/api/labs/`

## Key areas

| Area | Purpose |
|---|---|
| Lab auth / registration | Lab user onboarding |
| Assignments | Accept/reject order assignments |
| Collection | Home collection workflow APIs |
| Visits | Branch visit scheduling/check-in |
| Pricing | Branch service/package pricing catalog. Super Admin branch pricing lives under `/api/superadmin/labs/branches/<id>/pricing/`. |
| Reports | Coordination with diagnostics upload (report_id) |
| Monthly Revenue | Lab payout, business value, and platform fee for a month and branch |

See `labs/api/urls.py` for full route list. Permissions in `labs/api/permissions.py`.

## Side effects

- Accept assignment → creates logistics row + may notify diagnostics_engine
- `GET /api/labs/orders/` and assignment detail include `collection_type` (`HOME`/`VISIT`) from stored mode and `tests[]` with each test’s `is_home_collection_eligible`, `category`, `selling_price`, `tat_hours`, and `tat_label`
- List and assignment detail rows include `clinic_phone` from the encounter clinic primary contact, then secondary. Placeholder values such as `NA` are returned as blank
- Assignment detail also returns `patient_addresses`, `booking_address`, and `address_defaults` (city/state/pincode from booking, then clinic, then lab). Pending assignments can `PATCH /api/labs/orders/assignments/<id>/` or `PATCH /api/labs/orders/assignments/<id>/booking-address/` (ADR-L005)
- Pending assignments can `DELETE /api/labs/orders/assignments/<id>/booking-address/<patient_address_id>/` to remove a mistaken saved address and clear the booking snapshot when it matches
- List and assignment detail rows include `preferred_date` and `preferred_slot`. Pending or accepted assignments can `PATCH /api/labs/orders/assignments/<id>/booking-slot/` to add or update `preferred_date` (`YYYY-MM-DD`) and a supported `preferred_slot` window, and `DELETE` the same route to clear a mistaken slot. Pending writes store `operational_metadata.booking_slot`. Accept copies that preference into collection or visit logistics. Accepted home writes update `LabCollectionRequest.preferred_*` and leave `confirmed_*` unchanged
- List and assignment detail rows include `payment` (`lines`, `collected_amount`, `mrp`, `discount_amount`) from commercial `price_snapshot` values. Each line includes that test’s `mrp`, `discount_amount`, and `collected_amount`. Order totals are the sums of the lines. Rows also include `patient_agreed_to_booking` and `patient_agreed_amount`. Pending assignments can `PATCH /api/labs/orders/<id>/booking/` with `patient_agreed_to_booking`. Accept returns 400 until that confirmation matches the collected amount (ADR-L007)
- `GET /api/labs/dashboard/owner-summary/` and `GET /api/labs/dashboard/owner-business/` return Monthly Revenue for `month=YYYY-MM` and `branch_id=<uuid|all>`. Lab payout, business value, and platform fee use the same completed billable snapshots. `collected_amount` is null. Primary admin may pass `all` (ADR-L008)
- Check-in visit → provisions test executions
- Collection complete → updates diagnostics order status

## Errors

`LAB_ASSIGNMENT_REJECTED`, `COLLECTION_FAILED` — [ERRORS.md](../../shared_docs/ERRORS.md)

<!-- auto-generated:api:start -->
## Endpoint index (auto-generated from urls.py)

| Route | View | Source |
|---|---|---|
| `` | — | urls.py |
| `investigations/` | — | urls.py |
| `onboarding/` | as_view | urls.py |
| `me/` | as_view | urls.py |
| `dashboard/owner-summary/` | as_view | urls.py |
| `dashboard/owner-business/` | as_view | urls.py |
| `orders/` | as_view | urls.py |
| `orders/assignments/<uuid:assignment_id>/` | as_view | urls.py |
| `orders/assignments/<uuid:assignment_id>/booking-address/` | as_view | urls.py |
| `orders/assignments/<uuid:assignment_id>/booking-address/<uuid:patient_address_id>/` | as_view | urls.py |
| `orders/assignments/<uuid:assignment_id>/booking-slot/` | as_view | urls.py |
| `orders/<uuid:assignment_id>/booking/` | as_view | urls.py |
| `orders/<uuid:assignment_id>/accept/` | as_view | urls.py |
| `orders/<uuid:assignment_id>/reject/` | as_view | urls.py |
| `home-collections/` | as_view | urls.py |
| `home-collections/summary/` | as_view | urls.py |
| `phlebotomists/` | as_view | urls.py |
| `home-collections/<uuid:collection_id>/assign/` | as_view | urls.py |
| `home-collections/<uuid:collection_id>/start/` | as_view | urls.py |
| `home-collections/<uuid:collection_id>/collect/` | as_view | urls.py |
| `home-collections/<uuid:collection_id>/fail/` | as_view | urls.py |
| `home-collections/<uuid:collection_id>/retry/` | as_view | urls.py |
| `pricing/summary/` | as_view | urls.py |
| `pricing/services/` | as_view | urls.py |
| `pricing/packages/` | as_view | urls.py |
| `visit-appointments/summary/` | as_view | urls.py |
| `visit-appointments/` | as_view | urls.py |
| `visit-appointments/<uuid:visit_id>/confirm/` | as_view | urls.py |
| `visit-appointments/<uuid:visit_id>/check-in/` | as_view | urls.py |
| `visit-appointments/<uuid:visit_id>/complete/` | as_view | urls.py |
| `visit-appointments/<uuid:visit_id>/no-show/` | as_view | urls.py |
| `visit-appointments/<uuid:visit_id>/reschedule/` | as_view | urls.py |

<!-- auto-generated:api:end -->
