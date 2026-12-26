---
owner: doctor-team
module: doctor
version: 1.0
last_updated: 2026-12-27
reviewed_by: —
status: approved
---

# Architecture Decisions — doctor

## ADR-D001: Doctor profile separate from User

| Field | Value |
|---|---|
| Status | Accepted |
| Context | Auth vs clinical/business profile separation |
| Decision | `OneToOneField` to `account.User`; extended fields on `doctor` model |
| Consequences | All doctor APIs join user + doctor records |

## ADR-D002: KYC approval workflow

| Field | Value |
|---|---|
| Status | Accepted |
| Context | Regulatory requirement for prescribing doctors |
| Decision | `status`: pending → approved / rejected before full platform access |
| Consequences | Appointments may filter unapproved doctors |

## ADR-D003: JSON consultation_modes and languages_spoken

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Flexible arrays on profile for patient-facing search/filters |

## ADR-D004: Versioned doctor policy consent records

| Field | Value |
|---|---|
| Status | Accepted |
| Context | Phase 1 onboarding stored only three booleans, which cannot show policy type, version, timestamp, or accepted text. |
| Decision | Keep the existing phase 1 API keys and boolean mapping. Write `DoctorPolicyConsent` rows only for accepted flags, inside the existing registration transaction. |
| Consequences | Registration still succeeds if a client omits or sends false flags. Frontend onboarding continues to require all three checkboxes. Consent-record failure rolls back the new doctor account. |
| References | `docs/backend/Hospital-Management-API/` legal policy implementation plan |

## ADR-D005: PNG handwritten signature storage

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Keep the existing `KYCStatus.digital_signature` upload. Accept valid PNG files only, store new files under `doctor_signatures/{doctor_uuid}/` using the doctor-photo path format, and retrieve them through Django storage. |
| Consequences | Profile Settings and prescription rendering use the same stored file. Local media and later S3 use the same FileField path. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_DOCTOR_SIGNATURE_PNG_PLAN.md` |
