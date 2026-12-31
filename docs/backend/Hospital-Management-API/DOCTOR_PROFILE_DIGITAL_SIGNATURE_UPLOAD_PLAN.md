# Doctor Profile Digital Signature Upload

## Outcome

Approved doctors can upload a PNG signature from Profile Settings even when no `KYCStatus` row existed at login. The stored file is returned by `GET /api/doctor/kyc/status/` and used by the profile signature preview.

## Backend

- `KYCStatus.digital_signature` is a `FileField` with `max_length=255`.
- New files are stored as `doctor_signatures/{doctor_uuid}/{uuid}.png`.
- `PATCH /api/doctor/kyc/upload/digital-signature/` creates `KYCStatus` when missing and returns an absolute file URL.
- `GET /api/doctor/kyc/status/` serializes with the request so a stored signature has a usable URL.
- Migration `0035_kycstatus_digital_signature_max_length` widens the column and creates `KYCStatus` for approved doctors who do not have one.
- Super Admin approval continues to create `KYCStatus` in `approve_doctor`.

## Related frontend plan

[DOCTOR_PROFILE_DIGITAL_SIGNATURE_UPLOAD_PLAN.md](../../frontend/Hospital-Web-UI/DOCTOR_PROFILE_DIGITAL_SIGNATURE_UPLOAD_PLAN.md)
