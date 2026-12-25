---
owner: medicines-team
module: medicines
version: 1.1
last_updated: 2026-12-24
reviewed_by: —
status: draft
---

# Architecture Decisions — medicines

See [shared_docs](../../shared_docs/) for cross-app registries.

## ADR-001: Product_id is the catalog unique key

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Upsert `MedicineProduct` by Excel `Product_id` stored as `code`. Duplicate display names on different product ids are allowed. Duplicate `Product_id` rows in one file are skipped. |
| Consequences | Reimports update the same SKU. Sample catalogs can be replaced without using brand name as identity. |

## ADR-002: Salt is catalog text, snapshotted onto prescriptions

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Store salt or OTC key ingredients in `composition_text`. Search and Rx payloads expose it as `generic_name`/`composition`. `PrescriptionLine.generic_name_snapshot` copies `composition_text` at line creation. |
| Consequences | Historical prescriptions keep the salt text even if the catalog row later changes. Parsed ingredient graphs are out of scope. |

## ADR-003: Prefix-first typeahead with stem fallback

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Typed search returns brand-prefix hits first. Prefix hits rank by closeness to the typed query: exact brand, first-token match, then catalog frequency of the brand token. If the cap is not filled, it collects a 3-letter stem with PostgreSQL `ILIKE` and ranks by token edit distance, then salt. Transpositions and extra letters also try nearby spellings with bounded contains lookups and match any brand or salt token. Typed hybrid `q` skips the suggestion engine and caches the payload for 60 seconds. Lookups stay on `ILIKE` so btree/`gin_trgm` indexes apply. Full-catalog trigram sorts are not used on the typeahead path. |
| Consequences | `cro` can surface Crocin, `crocn` resolves to Crocin, `parcetamol` resolves to Paracetamol, and `oitn` / `oitnment` resolve to Ointment without waiting on a catalog-wide fuzzy scan. Salt queries can still return products whose brand name does not contain the query. Empty `q` still uses the suggestion engine for default chips when Medicines opens. |
| References | Catalog search and consultation request-volume work for prefix, typo, and idle-request behavior. |
