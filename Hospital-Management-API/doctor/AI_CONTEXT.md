---
owner: doctor-team
module: doctor
version: 1.0
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# doctor — AI Context



## Module Purpose

Doctor profiles, KYC, scheduling, fees, OPD status, dashboard APIs, and availability rules.

## Read First

- [docs/MODELS.md](docs/MODELS.md)
- [docs/API.md](docs/API.md)
- [docs/WORKFLOWS.md](docs/WORKFLOWS.md)

## Main Services

Scheduling, OPD check-in/out, profile updates — see `services/` and `api/views/`.

## Important Models

`doctor`, `DoctorPolicyConsent`, education, specialization, fees, working hours, OPD status, KYC documents

## Business Rules

- Doctor profile linked to `account.User`
- KYC verification gates certain dashboard features
- New doctor applications stay blocked until Super Admin approval
- Mandatory approval files are PAN, Aadhaar, and the registration certificate. Education, photo, and signature can be uploaded after login.
- Digital signature is a PNG on `KYCStatus.digital_signature`, stored as `doctor_signatures/{doctor_uuid}/{uuid}.png`.
- Phase-1 `clinic_id` is optional and, when present, is stored on `doctor.clinics`.
- Working hours drive appointment slot generation (with clinic/appointments)

## Do Not

- Duplicate patient or appointment ownership — consume via FK/API
