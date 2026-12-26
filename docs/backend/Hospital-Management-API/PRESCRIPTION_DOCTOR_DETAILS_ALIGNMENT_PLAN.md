# Prescription Doctor Details Alignment Plan

## Objective

Improve the alignment and readability of the existing doctor details in the prescription PDF without redesigning the template.

## Scope

- Template: `Hospital-Management-API/consultations_core/templates/prescriptions/prescription.html`
- Header include: `Hospital-Management-API/consultations_core/templates/prescriptions/_doctor_header_details.html`
- Summary data: `Hospital-Management-API/consultations_core/services/consultation_summary_service.py`

Preview HTML, persisted PDF, and WhatsApp download continue to use the same summary and template path.

## Doctor details

Keep these four lines in the existing top-right header:

1. Doctor full name
2. Professional qualification / designation (`doctor.title`, then `primary_specialization`)
3. Medical registration number from `Registration.medical_registration_number` whenever the record has one, including unverified records
4. Contact number from `doctor.secondary_mobile_number`, then user `username` if it looks like a phone

Do not hardcode doctor values. Omit a line when the value is missing. Do not print `-`, `NA`, `None`, or `null`. Display the stored mobile as-is.

## Alignment

- Keep the doctor block on the right of the header.
- Left-align all four lines within that block so they share one left edge.
- Keep the name bold and slightly more prominent.
- Use consistent spacing for registration and mobile.
- Keep Arial and the existing professional header colours.
- Wrap long names and qualifications so they stay inside the header column and A4 margin.

## Out of scope

- Clinic, patient, diagnosis, medicine, and recommended-test changes
- Prescription redesign
- Doctor registration or consultation workflow changes
- PDF generation or WhatsApp delivery logic changes
- Signature-block and footer redesign
