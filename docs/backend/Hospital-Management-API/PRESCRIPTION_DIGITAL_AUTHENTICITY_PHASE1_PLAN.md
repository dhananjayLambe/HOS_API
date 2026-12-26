# Prescription Digital Authenticity Indicator – Phase 1

## Objective

Add a professional digital-generation indicator to BiggCare AI prescriptions and replace the misleading footer verification sentence.

## Scope

- Template: `Hospital-Management-API/consultations_core/templates/prescriptions/prescription.html`
- Indicator text: `Digitally Generated Prescription` / `Issued through BiggCare AI EMR`
- Footer text: `This prescription was generated electronically through BiggCare AI EMR.`
- Keep doctor name, qualification, registration number, and uploaded handwritten signature image
- Keep existing footer branding and layout

## Out of scope

- QR generation
- Public verification APIs
- Database migrations or new models
- Cryptographic signature claims
- `prescription-preview.tsx`
- WhatsApp delivery and PDF persistence changes

## Phase 2 note

Phase 2 may introduce QR-based prescription verification using a unique verification token, document integrity hash, server-side validation and a public verification page. The future verification flow must not expose patient clinical information publicly.
