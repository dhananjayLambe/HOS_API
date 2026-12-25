---
owner: medicines-team
module: medicines
version: 1.1
last_updated: 2026-12-24
reviewed_by: —
status: approved
---

# Business Flow — medicines

## Purpose

Medicine master catalog and search/autofill engines for prescription entry in consultations_core.

## Actors

Doctor (search during Rx), admin (import catalog).

## Key capabilities

- Catalog identity is `MedicineProduct.code` (Excel `Product_id`). The same display name may exist on different product ids.
- Import via `import_medicines` upserts by `Product_id`. `--otc` marks OTC rows. Duplicate `Product_id` rows in a file are skipped.
- Search matches brand name and salt/`composition_text`. Prefix hits return first and rank by closeness to the typed query: exact brand, first-token match, then catalog frequency of the brand token. Typo queries use a 3-letter stem and edit-distance ranking. Transpositions and extra letters also try nearby spellings and match any brand or salt token, including partial spellings such as `oitn` and `oitnment` for Ointment.
- Typed hybrid search is search-only. Empty `q` still returns ranked suggestions.
- Suggestions and hybrid search read `medicines_medicineproduct`. Master display names live in `brand_name`.
- Empty-query global suggestions use `is_common` rows. Doctor, patient, and diagnosis history still contribute even when a product is not marked common. If the catalog has no `is_common` rows, defaults fall back to one clinic-common brand such as Crocin or Dolo.
- Autofill maps imported formulation and pack signals onto dose, route, and instruction templates.
- Search and hybrid payloads include salt, `is_otc`, and `prescription_required`.
- Opening Medicines fetches default hybrid suggestions once for the current encounter and diagnosis set. Those defaults rank this doctor's usual medicines, then diagnosis and patient history, then common catalog rows.
- Typed medicine search still sends hybrid search only while the doctor is typing.
- Opening Investigations fetches live suggestions once for the current encounter and diagnosis set.

## Catalog import

1. Apply medicines migrations, including catalog fields and trigram indexes.
2. If replacing a sample catalog, detach prescription lines first (`clear_sample_medicines`) so history snapshots stay intact.
3. Import prescription workbooks, then the OTC workbook with `--otc`.
4. Reimports upsert by `Product_id`. Excel workbooks stay outside git.

## Integration

Consumed by `consultations_core` Prescription and PrescriptionLine models — no separate patient-facing API for Rx catalog browsing in most flows.

When a prescription line is saved against a catalog product, `generic_name_snapshot` stores `composition_text` (truncated to 255). Later catalog edits do not rewrite historical snapshots.

Base API: `/api/medicines/`

## Services

Search, autofill, and import live under `services/` — see [SERVICES.md](SERVICES.md).
