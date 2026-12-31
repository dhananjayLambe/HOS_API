---
owner: doctor-team
module: doctor
version: 1.0
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Changelog — doctor

## 2026-12-30

- Digital signature uploads now store `doctor_signatures/{doctor_uuid}/{uuid}.png` on a 255-character `KYCStatus.digital_signature` field. Missing `KYCStatus` rows are created on upload and backfilled for already approved doctors. Profile KYC can upload a PNG without the rest of the KYC card being in edit mode.
- Added OTP-secured onboarding draft, resume, and submit with mandatory documents and blocked login until approval.
- Added document version history, duplicate alerts, and review events.
- Restored the earlier public 5-step phase-1 registration form. The registration page no longer starts with OTP. Login remains blocked until Super Admin approval.
- Public phase-1 registration now requires Aadhaar, PAN, and medical registration certificate uploads and stores them on the existing GovernmentID and Registration file fields.
- Super Admin approval now creates `KYCStatus` when missing and marks PAN, Aadhaar, and registration as approved so the doctor profile KYC cards show Verified.
- Phase-1 registration now persists optional `clinic_id` on `doctor.clinics`. The profile Clinic tab shows the linked clinic as read-only.

## 2026-12-27

- Digital signature upload now accepts PNG only, validates image content, and stores new files under `doctor_signatures/{doctor_uuid}/`.

## 2026-06-27

- Documentation First v2: MODELS, API, WORKFLOWS, PERMISSIONS
