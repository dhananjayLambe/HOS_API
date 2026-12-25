---
owner: medicines-team
module: medicines
version: 1.1
last_updated: 2026-12-24
reviewed_by: —
status: approved
---

# Services — medicines

Medicine catalog search and prescription autofill engines.

| Service area | Purpose |
|---|---|
| Search engines | Prefix-first brand and salt lookup for Rx entry, with closeness ranking for short prefixes and stem plus nearby-spelling fallback for typos |
| Suggestion engine | Empty-query hybrid defaults from doctor usage, diagnosis, patient history, and common catalog rows |
| Autofill | Template-driven prescription completion from formulation and pack |
| Import | `import_medicines` upsert by `Product_id`; `--otc` for the OTC workbook |

## Consumers

consultations_core — prescription module.

Base API: `/api/medicines/`

Logic-heavy app — business rules in `services/` (13 modules approximate).
