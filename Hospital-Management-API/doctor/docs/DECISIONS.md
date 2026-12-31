---
owner: doctor-team
module: doctor
version: 1.0
last_updated: 2026-12-30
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

## ADR-D006: Doctor registration stays blocked until Super Admin approval

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-30 |
| Context | Phase 1 created active pending doctors without files, so OTP login could succeed before review. |
| Decision | Public registration uses the earlier 5-step phase-1 form with no OTP gate on that page. New applications stay `account_access_status=blocked` and keep `User.is_active=False` until Super Admin approval. Login uses account access status. |
| Alternatives | OTP-first registration with mandatory document upload before submit; allow login immediately after registration. |
| Consequences | The public registration UI posts to `/api/doctor/onboarding/phase1/`. Login OTP on `/auth/login/` is unchanged. Super Admin approval is still required before doctor login. |
| References | [SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md) |

## ADR-D007: Profile KYC status follows Super Admin approval

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-30 |
| Context | Super Admin approval set doctor-level KYC flags, but the profile page reads per-document `KYCStatus` fields. Phase-1 registration did not create that row, so approved doctors still saw Pending Verification. |
| Decision | Approval creates `KYCStatus` when missing and marks PAN, Aadhaar, and registration as approved. The KYC status API also reports those three documents as approved when the application is already approved. Education, photo, and signature stay pending until post-login upload and review. |
| Alternatives | Require Super Admin to re-approve existing doctors; keep profile badges tied only to a pre-existing `KYCStatus` row. |
| Consequences | Newly approved and already approved doctors see Verified for the registration documents. Dashboard clinic context still depends on `doctor.clinics`. |
| References | [SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md) |

## ADR-D005: PNG handwritten signature storage

| Field | Value |
|---|---|
| Status | Accepted |
| Decision | Keep the existing `KYCStatus.digital_signature` upload. Accept valid PNG files only, store new files as `doctor_signatures/{doctor_uuid}/{uuid}.png`, and retrieve them through Django storage. The FileField `max_length` is 255 so the stored path is not truncated. |
| Consequences | Profile Settings and prescription rendering use the same stored file. Local media and later S3 use the same FileField path. Approved doctors without a `KYCStatus` row get one so a later signature upload has a place to land. |
| References | `HOS_API/docs/backend/Hospital-Management-API/PRESCRIPTION_DOCTOR_SIGNATURE_PNG_PLAN.md` |
