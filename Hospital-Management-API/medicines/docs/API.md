---
owner: medicines-team
module: medicines
version: 1.1
last_updated: 2026-12-24
reviewed_by: —
status: draft
---

# API Reference — medicines

See [shared_docs](../../shared_docs/) for cross-app registries.

<!-- auto-generated:api:start -->
## Endpoint index (auto-generated from urls.py)

| Route | View | Source |
|---|---|---|
| `suggestions/` | as_view | urls.py |
| `hybrid/` | as_view | urls.py |

<!-- auto-generated:api:end -->

## Catalog fields on suggestion and hybrid rows

Each medicine row includes:

| Field | Source |
|---|---|
| `brand_name` | `MedicineProduct.brand_name` |
| `generic_name` / `composition` | `MedicineProduct.composition_text` |
| `strength` | `MedicineProduct.strength_label` |
| `drug_type` / `formulation` | formulation master name |
| `is_otc` | OTC import flag |
| `prescription_required` | catalog prescription flag |
| `autofill` | dose, frequency, timing, duration, route, instructions |

`GET /api/medicines/hybrid/?q=` searches brand name and salt. Prefix matches rank first, ordered by closeness to the typed query so a short prefix such as `cro` can surface Crocin. Queries with typos still resolve through stem and edit-distance ranking, including transpositions such as `oitn` and `oitnment` matching Ointment. Typed `q` skips suggestion ranking and is cached briefly by normalized query and limit. Empty `q` returns ranked suggestions for the open Medicines section: this doctor's usual medicines first, then diagnosis, patient history, and common catalog rows.

