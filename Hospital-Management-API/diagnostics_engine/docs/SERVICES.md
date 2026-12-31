---
owner: diagnostics_engine-team
module: diagnostics_engine
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# Services — diagnostics_engine

## routing/

| Responsibility | Lab eligibility, scoring, assignment creation |
|---|---|
| Dependencies | labs (branches, pricing), patient location |
| Transaction | Atomic routing run + assignment |
| Retry | Routing may be re-triggered on failure |
| Debug | `DIAGNOSTICS_ROUTING_JOURNEY_LOG` env |

## reports/

| Responsibility | Upload validation, S3 storage, delivery, immutability |
|---|---|
| Dependencies | S3, notifications, Celery |
| Transaction | Per-report atomic updates |
| Retry | Delivery retry via append-only logs |

## domain/

| Module | Role |
|---|---|
| `order_status.py` | `OrderStatusAggregationService` — roll up line states |
| `package_orders.py` | Expand packages at confirm |
| `investigation_resolution.py` | ALL-items home eligibility, mode derivation, post-routing recompute |
| `order_creation.py` | Persist item home flags and `sample_collection_mode` |

## CancellationService

Cancels package lines with cascade to test lines. See [WORKFLOWS.md](WORKFLOWS.md).

## Management commands

Catalog sync, routing debug, lab onboarding validation — see `management/commands/`.

`sync_diagnostic_services` and `sync_diagnostic_packages` upsert CSV master rows, then soft-deactivate active catalogue rows whose codes are missing from those master files. Dry-run reports extras without writing. Historical order rows are kept.

`cleanup_await_test_services` soft-deactivates leftover `Await <number>` catalogue rows created by workspace seed/test helpers. It does not delete order history.

`cleanup_booking_test_services` soft-deactivates leftover `Booking Test` catalogue rows created by booking test helpers. It does not delete order history or historical prices.

`cleanup_perf_panel_test_services` soft-deactivates leftover `Perf Panel <number>` catalogue rows created by workspace performance seed helpers. It does not delete order history.

`backfill_mixed_collection_mode` recomputes pending assignment collection mode after the ALL-items rule. Accepted mixed HOME orders are listed for manual review.
