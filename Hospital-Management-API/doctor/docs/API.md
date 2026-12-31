---
owner: doctor-team
module: doctor
version: 1.0
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# API Reference — doctor

## Base paths

| Prefix | Purpose |
|---|---|
| `/api/doctor/` | Profile, KYC, scheduling, auth |
| `/api/v1/doctors/` | Dashboard APIs |

## Key endpoint groups

| Group | Examples |
|---|---|
| Auth | Login, logout, token refresh |
| Onboarding | Phase 1 registration, OTP draft/resume/submit, KYC upload, verify |
| Profile | CRUD profile, photo, signature, bank |
| Credentials | Education, specialization, licenses |
| Scheduling | Working hours, leaves, availability preview, OPD check-in/out |
| Fees | Fee structure, follow-up/cancellation policies |
| Search | Doctor search for appointments |

See `doctor/api/urls.py` and `doctor/api/dashboard_urls.py`.

## Side effects

- Profile update signals → cache invalidation
- OPD check-in → queue_management sync
- Working hours → appointments slot generation input
- Phase 1 onboarding (`POST /api/doctor/onboarding/phase1/`) keeps the existing request and response keys, including `terms_conditions_accepted`, `data_storage_consent`, and `digital_signature_consent`. When those flags are true, the same atomic transaction also writes `DoctorPolicyConsent` records. Consent-record failure rolls back registration. The serializer still accepts false or omitted flags.
- Public phase-1 registration accepts `multipart/form-data` and requires `pan_card_file`, `aadhar_card_file`, and `registration_certificate`. PAN and Aadhaar files must be PDF, JPG, JPEG, or PNG under 2MB. The registration certificate uses the same types under 5MB. Files are stored on the existing `GovernmentID` and `Registration` rows created in the same transaction. Nested `user`, `government_ids`, and `registration` objects may be sent as JSON strings in the multipart body. Optional `clinic_id` is stored on `doctor.clinics` when provided.
- `GET /api/doctor/kyc/status/` returns per-document `detailed_status` and `digital_signature`. After Super Admin approval, PAN, Aadhaar, and medical registration are `approved` even if the `KYCStatus` row was missing before approval. Education and photo stay pending until those post-login uploads are reviewed. `digital_signature` is an absolute file URL when a PNG is stored, and `null` when it is not.
- `PATCH /api/doctor/kyc/upload/digital-signature/` creates `KYCStatus` when the doctor has none, accepts a PNG up to 2 MB, and stores it as `doctor_signatures/{doctor_uuid}/{uuid}.png`. The success payload includes `digital_signature` and `digital_signature_path`.
- `PATCH /api/doctor/profile/` accepts `clinics` as a list of clinic IDs so an approved doctor can attach a clinic after login.

<!-- auto-generated:api:start -->
## Endpoint index (auto-generated from urls.py)

| Route | View | Source |
|---|---|---|
| `address/` | address_view | urls.py |
| `` | — | urls.py |
| `check-doctor-user/` | as_view | urls.py |
| `onboarding/phase1/` | as_view | urls.py |
| `profile/` | as_view | urls.py |
| `login/` | as_view | urls.py |
| `logout/` | as_view | urls.py |
| `token/refresh/` | as_view | urls.py |
| `token/verify/` | as_view | urls.py |
| `register/` | as_view | urls.py |
| `doctor-details/` | as_view | urls.py |
| `user-details/` | as_view | urls.py |
| `proflie-details/` | as_view | urls.py |
| `helpdesk/pending-requests/` | as_view | urls.py |
| `helpdesk/approve/<uuid:helpdesk_user_id>/` | as_view | urls.py |
| `registration/` | as_view | urls.py |
| `government-id/` | government_id_view | urls.py |
| `bank-details/` | bank_details_view | urls.py |
| `bank-details/<int:pk>/` | bank_details_detail_view | urls.py |
| `upload-photo/` | as_view | urls.py |
| `me/` | as_view | urls.py |
| `kyc/upload/registration/` | as_view | urls.py |
| `kyc/upload/education/` | as_view | urls.py |
| `kyc/upload/govt-id/` | as_view | urls.py |
| `kyc/upload/digital-signature/` | as_view | urls.py |
| `kyc/status/` | as_view | urls.py |
| `kyc/admin-verify/<uuid:doctor_id>/` | as_view | urls.py |
| `search-doctors/` | as_view | urls.py |
| `doctors-availability/` | as_view | urls.py |
| `doctor-leave-create/` | as_view | urls.py |
| `doctor-leave-list/` | as_view | urls.py |
| `doctor-leave-update/<uuid:pk>/` | as_view | urls.py |
| `doctor-leave-delete/<uuid:pk>/` | as_view | urls.py |
| `working-hours/` | as_view | urls.py |
| `availability-preview/` | as_view | urls.py |
| `opd-status/check-in/` | as_view | urls.py |
| `opd-status/check-out/` | as_view | urls.py |
| `opd-status/` | as_view | urls.py |

<!-- auto-generated:api:end -->
