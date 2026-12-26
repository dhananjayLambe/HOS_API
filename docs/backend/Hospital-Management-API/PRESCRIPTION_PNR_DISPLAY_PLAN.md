# Prescription PNR on PDF

## Objective

Show the existing prescription PNR on the generated prescription PDF immediately after the patient/date row.

## Scope

- Template: `Hospital-Management-API/consultations_core/templates/prescriptions/prescription.html`
- Source value: existing `prescription.pnr` from the consultation summary (`Prescription.prescription_pnr`)
- Placement: one left-aligned row after the patient/date row
- Typography: reuse `.row` so the line matches `Patient:` / `Date:` (14px, bold label, left alignment)
- Missing PNR: display `-`

## Out of scope

- Consultation summary service changes
- Web preview (`prescription-preview.tsx`)
- WhatsApp delivery and PDF persistence
- New models or migrations

## Tests

- Branding sample HTML includes `PNR:` and the sample PNR value
- Lite HTML includes the consultation prescription PNR after clinical data is seeded
- Sample PDF remains one A4 page
