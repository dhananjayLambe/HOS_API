# Mixed Home/Visit Order Type Fix

## Rule

Home collection is valid only when **every** active test or package on a diagnostic order is home-eligible. If any item requires a lab visit, `sample_collection_mode` is `lab` and the lab UI Type is **Visit**.

A package is home-eligible only when the branch package SKU supports home collection **and** every contained service can be home-collected.

If the fulfilling branch or organization cannot offer home collection, an otherwise all-home order is stored as `lab`.

## What changed

- Order creation and pre-booking recommendation use the ALL-items rule.
- After routing assigns a branch, item `is_home_collection_eligible` and order mode are recomputed from that branch’s pricing.
- Lab order list/detail APIs expose per-test `tests[].is_home_collection_eligible`.
- The lab UI Type follows stored mode. Each investigation row uses that test’s own eligibility.
- Pending mixed HOME assignments are rewritten with `python manage.py backfill_mixed_collection_mode`. Accepted orders are listed for manual review and are not rewritten.

## Out of scope

Booking address, slots, price, Accept validation, multi-lab splitting, WhatsApp, and automatic rewrite of accepted logistics rows.

## Living docs

- `Hospital-Management-API/diagnostics_engine/docs/` ADR-006
- `Hospital-Management-API/labs/docs/` ADR-L004
