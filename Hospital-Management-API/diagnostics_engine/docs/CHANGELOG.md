---
owner: diagnostics_engine-team
module: diagnostics_engine
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: approved
---

# Changelog — diagnostics_engine

## 2026-12-28

- Order `sample_collection_mode` is home only when every item is home-eligible (ADR-006)
- New diagnostic orders set `booking_info_source` to `not_provided` so end consultation can create the order
- Routing recomputes item eligibility and mode after branch assignment
- Routing snapshots assigned-branch prices onto items created with `pricing_pending_branch`
- Added `backfill_pending_branch_pricing` for assigned orders that still have pending branch prices
- Added `backfill_mixed_collection_mode` for pending mixed HOME orders

## 2026-06-27

- Documentation First v2 rollout: structured docs/, AI_CONTEXT.md
- Migrated pricing_rules, order_lifecycle, fulfillment_rules, truth table into standard files
- Added WORKFLOWS sequence diagrams for booking and report delivery
- Registered lifecycles in shared status_registry
