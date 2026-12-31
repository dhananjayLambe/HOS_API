---
owner: consultations_core-team
module: consultations_core
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# Services — consultations_core

## EncounterStateMachine

| Responsibility | All encounter status transitions |
|---|---|
| Dependencies | AuditService, queue sync |
| Transaction | `@transaction.atomic` |
| Invalid transitions | Raises ValidationError |

## end_consultation_service

| Responsibility | Finalize Rx, generate PDF, S3 upload, queue WhatsApp |
|---|---|
| Dependencies | S3, notifications, Celery |
| Async | `PRESCRIPTION_WHATSAPP_ASYNC` |

## prescription_pdf_service / prescription_branding

| Responsibility | Render `prescription.html` to PDF and persist `Prescription.pdf_file` |
|---|---|
| Branding | `prescription_branding.with_prescription_branding()` copies the BiggCare AI logo into media and supplies `brand_logo_src`. It also embeds the doctor's stored PNG signature as `signature_src` when available |
| Header | Clinic-left / doctor-right layout with purple names, white background, black supporting details, and a thin light-purple divider. Clinic address shows street/locality and city. Doctor block remains left-aligned: name, qualification, registration number, mobile. Patient and date share the first details row; the prescription PNR is shown on the next left-aligned row |
| Footer | Logo bottom-left; existing signature block bottom-right. A small digital-generation indicator sits after sign-off. Footer text states the prescription was generated electronically through BiggCare AI EMR |

## Investigation / template services

Pre-consultation templates, dynamic validation — see `services/` and parent docs in `HOS_API/docs/backend/`.

`services/preconsultation_specialty.py` maps doctor profile specialty labels to template catalog keys before `ConsultationEngine.get_pre_consultation_template()` runs.

## Domain

`domain/audit.py`, `domain/encounter_status.py` — normalization and audit helpers.
