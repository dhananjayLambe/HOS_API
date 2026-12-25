---
owner: medicines-team
module: medicines
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: draft
---

# Changelog — medicines


## 2026-12-25

- Opening the Medicines section loads default hybrid suggestions once, so the doctor can add usual medicines without typing. Typed search is unchanged.
- Empty-query defaults fall back to clinic-common brands when the catalog has no `is_common` rows and the doctor has no usage history yet.

## 2026-12-24

- Catalog import stores `composition_text`, `prescription_required`, form, strength, and pack from Excel `Product_id` rows.
- Search uses indexed brand and salt lookup; suggestion/hybrid payloads include salt, OTC, and prescription-required flags.
- Prescription lines snapshot salt from `composition_text`.
- Typed search is prefix-first, typo-tolerant, and search-only on hybrid `q`. Consultation typeahead no longer requests suggestions until the doctor types.
- Short prefix hits rank by closeness to the typed query, so `cro` can surface Crocin instead of only earlier alphabetical `cro*` brands.
- Typo search also tries nearby spellings and later brand or salt tokens, so transpositions such as `oitn` and `oitnment` can surface Ointment.

## 2026-06-27

- Initial documentation scaffold (Documentation First v2)
