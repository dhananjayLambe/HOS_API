---
owner: consultations_core-team
module: consultations_core
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# Architecture Decisions — consultations_core

## ADR-C001: Encounter as single source of truth

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | `Encounter.status` drives UX; never infer from form completeness |
| References | `support_documents/consultaiton_all_details.txt` |

## ADR-C002: Strict forward-only state machine

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | `EncounterStateMachine.ALLOWED_TRANSITIONS` — no rollback |
| Consequences | Invalid transitions raise ValidationError |

## ADR-C003: One visit = one encounter

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Resume active encounter instead of creating duplicates |

## ADR-C004: Unified consultation tagging

| Field | Value |
|---|---|
| Status | Accepted |
| References | `HOS_API/docs/backend/Hospital-Management-API/UNIFIED_CONSULTATION_TAGGING_STANDARD.md` |

## ADR-C005: Prescription footer brand mark

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Render the official BiggCare AI logo at the bottom-left of the prescription PDF, opposite the existing doctor signature block. Keep the current computer-generated disclaimer. Embed the logo as a data URI after copying it into `MEDIA_ROOT/branding/`. |
| Consequences | Preview HTML, download PDF, and WhatsApp download use the same branded PDF. No digital-verification claim is added. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_FOOTER_LOGO_IMPLEMENTATION_PLAN.md` |

## ADR-C006: Prescription header doctor details alignment

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Keep doctor name, qualification, registration number, and mobile in the existing top-right prescription header, left-aligned as a single block. Source values from doctor, user, and registration records. Show `Registration.medical_registration_number` whenever the record has one. Omit missing optional lines instead of printing placeholders. |
| Consequences | Preview HTML, download PDF, and WhatsApp download use the same header. Clinic, patient, clinical content, signature block, and footer stay unchanged. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_DOCTOR_DETAILS_ALIGNMENT_PLAN.md` |

## ADR-C007: Prescription header purple branding

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Apply subtle BiggCare purple styling to the existing prescription header only: clinic and doctor names `#512080`, white background, black supporting details, and divider `#BBA4D2`. Keep current name sizes, clinic-left/doctor-right layout, and all non-header content. |
| Consequences | Preview HTML, download PDF, and WhatsApp download share the same branded header. The sample prescription remains one A4 page. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_PURPLE_HEADER_STYLING_PLAN.md` |

## ADR-C008: Prescription header clinic address

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Show clinic street/locality and city in the prescription header. Omit state and pincode. Keep phone and email. |
| Consequences | Preview HTML, download PDF, and WhatsApp download use the same shorter clinic address. Full clinic address records remain unchanged. |

## ADR-C009: Prescription handwritten signature image

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Render the doctor's stored PNG signature above the doctor name in the existing prescription signature block. Embed the image as a data URI at HTML/PDF render time. Keep the underscore placeholder when no valid PNG is stored. |
| Consequences | Preview HTML and generated PDFs show the current stored signature. PDF generation and WhatsApp delivery flow stay unchanged. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_DOCTOR_SIGNATURE_PNG_PLAN.md` |

## ADR-C010: Prescription digital-generation indicator

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Show a small "Digitally Generated Prescription" indicator after the doctor sign-off block. Replace the footer sentence "Valid if digitally verified." with "This prescription was generated electronically through BiggCare AI EMR." Do not claim cryptographic, QR, or government verification. |
| Consequences | Preview HTML and generated PDFs use the same indicator and footer wording. WhatsApp continues to send the stored PDF. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_DIGITAL_AUTHENTICITY_PHASE1_PLAN.md` |
| Phase 2 | QR-based prescription verification may later use a unique verification token, document integrity hash, server-side validation and a public verification page. That future flow must not expose patient clinical information publicly. |

## ADR-C011: Clinical template content uniqueness

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Reject a new or updated clinical template when the same doctor already has an active template with the same consultation type and normalized clinical content, even if the name differs. Keep unique names per doctor. Do not compare templates across doctors. |
| Consequences | Save Template shows the existing side-toaster validation message. Soft-deleted templates do not block recreating the same content. Existing duplicate rows are left in place. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_TEMPLATE_DUPLICATE_PREVENTION_PLAN.md` |

## ADR-C012: Pre-consultation specialty aliases and physician fallback

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Resolve doctor `primary_specialization` to pre-consultation template keys through aliases. Map `General`, `General Practitioner`, `GEN`, and `GP` to `physician`. If the specialty is still not in the catalog, fall back to `physician` when that template exists. |
| Consequences | Default General doctors can load Record Vitals and other pre-consult forms. Configured specialties such as gynecology keep their own templates. |
| References | `HOS_API/.cursor/plans/vitals_template_hang_666b7e05.plan.md` |
