---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: draft
---

# Changelog — superadmin

## 2026-12-31

- Added Super Admin clinic list, detail, approve, reject, activate, and deactivate APIs
- Clinic-admin login now requires clinic approval and active access
- Connected overview clinic approval queue to pending clinic status
- Clinic approval now also sets `is_approved`, `kyc_completed`, and `kyc_verified`

## 2026-12-30

- Added Super Admin session, navigation, overview, and module access APIs
- Added portal permission catalog with `resource.action` keys
- Added doctor list, review, document streaming, approval, rejection, and registration-request delete APIs
- Connected overview doctor metrics to locked onboarding statuses
- Added doctor deactivate, legacy KYC listing and streaming, and visible review action errors
- Super Admin KYC now lists every uploaded doctor file, including photo, signature, and membership certificates
- Doctor approval completeness now requires PAN, Aadhaar, and the medical registration certificate. Education, profile photo, and digital signature stay post-login uploads.
- Doctor approval now writes `KYCStatus` so the doctor profile shows PAN, Aadhaar, and registration as Verified.
