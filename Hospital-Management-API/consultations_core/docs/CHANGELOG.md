---
owner: consultations_core-team
module: consultations_core
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# Changelog — consultations_core

## 2026-12-31

- `GET /api/consultations/pre-consult/template/` maps default doctor specialty `General` (and `General Practitioner` / `GEN`) to the `physician` template. Unknown specialties fall back to `physician` so Record Vitals can load.

## 2026-12-27

- A doctor cannot save a clinical template when another of that doctor's active templates already has the same clinical data, even if the name is different. Other doctors can still save the same content. The Save Template toaster shows the existing validation error.
- Empty clinical templates are rejected when diagnosis, medicines, investigations, advice, and follow-up are all empty.
- Prescription PDF header uses subtle BiggCare purple branding: clinic and doctor names in `#512080`, white header background, black supporting details, and a thin `#BBA4D2` divider. Layout and remaining prescription content are unchanged.
- Prescription header clinic address now shows street/locality and city only. State and pincode are omitted.
- Generated prescriptions show the doctor's uploaded PNG signature above the doctor name when a valid signature is stored. The underscore placeholder remains when no signature is available.
- Prescription PDFs show a small "Digitally Generated Prescription" indicator and the footer now states that the prescription was generated electronically through BiggCare AI EMR. No QR or cryptographic verification is claimed.
- Prescription PDFs show the existing prescription PNR on a left-aligned row immediately after the patient and date line.

## 2026-12-26

- Prescription PDF header doctor details are left-aligned in the top-right block: name, qualification, registration number, and mobile. Missing optional values are omitted.
- Prescription PDF footer shows the BiggCare AI logo opposite the existing doctor signature block. Disclaimer text is unchanged.

## 2026-12-24

- `PrescriptionLine.generic_name_snapshot` stores catalog `composition_text` when a line is created from a `MedicineProduct`.

## 2026-06-27

- Documentation First v2 structured docs
- Converted support_documents/*.txt into BUSINESS_FLOW and WORKFLOWS
- Added consultation completion and WhatsApp prescription sequence diagrams
