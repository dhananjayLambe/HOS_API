# Prescription Footer Logo Implementation Plan

## Objective

Add the official BiggCare AI logo to the existing prescription PDF footer, opposite the doctor signature, without redesigning the prescription.

## Scope

- Template: `Hospital-Management-API/consultations_core/templates/prescriptions/prescription.html`
- PDF persist: `Hospital-Management-API/consultations_core/services/prescription_pdf_service.py`
- Preview HTML/PDF: `Hospital-Management-API/consultations_core/api/views/consultation.py`
- Branding helper: `Hospital-Management-API/consultations_core/services/prescription_branding.py`
- Logo asset: `Hospital-Management-API/consultations_core/static/prescriptions/biggcare_ai_logo.png`

## Layout

Two-column footer:

- Left: BiggCare AI logo, original aspect ratio, bottom-left aligned
- Right: existing signature line, doctor name, qualification, registration number

Keep the existing computer-generated prescription disclaimer. Do not add digital-verification or certificate-backed signing claims.

## Rendering

- Commit the logo as an app static asset because `media/` is gitignored.
- Copy the logo into `MEDIA_ROOT/branding/` during prescription HTML/PDF rendering.
- Embed the logo as a data URI so iframe preview, download PDF, and WhatsApp download all show the same image.

## Out of scope

- Prescription redesign
- KYC signature image rendering
- WhatsApp, S3, or end-consultation workflow changes
