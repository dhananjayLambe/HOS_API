---
owner: clinic-team
module: clinic
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: approved
---

# Business Flow — clinic

Clinic entity setup: location, schedules, billing configuration, doctor affiliation.

Clinic approval (`status`, `is_approved`, `kyc_completed`, `kyc_verified`) is separate from clinic-admin KYA and from clinic access (`access_status`). Super Admin reviews clinics through `/api/superadmin/clinics/`. Approving a clinic sets those approval and KYC flags. `is_featured` stays a separate search flag. Clinic-admin login requires approved status, active access, and verified KYA.

## Models

Clinic, schedules, billing — 14 models approximate.

## Consumers

doctor, appointments, hospital_mgmt.

Base API: `/api/clinic/`

## Role

Supporting domain — enables scheduling and doctor-clinic relationships.
