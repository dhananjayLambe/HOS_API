# Default medicine suggestions on Medicines open

## Goal

When the Medicines section is open, show default chips immediately so the doctor can add usual medicines without typing.

## Behavior

- Opening Medicines sends one `GET /api/medicines/hybrid/` request with no `q`.
- Defaults rank this doctor's past medicines, then diagnosis and patient history, then common catalog rows.
- The request is keyed by doctor, patient, consultation, and diagnosis. Re-renders do not refetch.
- Typing still uses the existing 150ms debounced hybrid search.
- Clearing the search box restores the cached default chips.
- Selecting a default chip uses the hybrid autofill payload for dose, route, and instructions.

## Files

- `Hospital-Web-UI/medixpro/medixpro/hooks/useMedicineSearch.ts`
- `Hospital-Web-UI/medixpro/medixpro/lib/medicineHybridApi.ts`
- `Hospital-Web-UI/medixpro/medixpro/components/consultations/consultation-section.tsx`

## Verification

- Open Medicines with an empty search and confirm default chips appear.
- Select a chip and confirm dose/route autofill.
- Type `cro` and confirm Crocin search still works.
- Confirm idle Medicines produces one empty-`q` hybrid GET, then no further requests until typing.
