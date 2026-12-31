---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: draft
---

# Business Flow — superadmin

## Purpose

Provide the Super Admin portal APIs used by `/super-admin-dashboard/`.

## Actors

| Actor | Access |
|---|---|
| Super Admin | JWT session, navigation, overview, and permitted modules |
| Doctor, helpdesk, clinic admin, labadmin | Denied |

## Flow

1. Super Admin logs in with shared staff OTP in `account`.
2. The UI stores JWT and opens `/super-admin-dashboard/`.
3. The dashboard loads `GET /api/superadmin/me/`.
4. Navigation and pages use the returned portal permissions.
5. Doctor applications are reviewed under `/super-admin-dashboard/doctors/` before login is allowed.
6. Clinic registrations are reviewed under `/super-admin-dashboard/clinics/`. Approving a clinic sets `status=approved`, `is_approved`, `kyc_completed`, and `kyc_verified`. Clinic-admin KYA and clinic access stay separate. Clinic-admin login requires approved clinic status, active access, and verified KYA.
7. Approve, reject, delete, and remove-from-platform actions show the API result. Approved doctors are deactivated rather than deleted, so clinical history stays. Versioned and legacy KYC files stream through authenticated APIs.
8. The KYC tab lists uploaded document names. Doctor detail shows every expected KYC item as Uploaded or Not uploaded, with View and Download for stored files.
9. Approval completeness means PAN, Aadhaar, and the medical registration certificate are present, either as current document versions or as the registration file fields. Education certificate, profile photo, and digital signature can be uploaded after the doctor logs in and do not block approval.
10. Approval creates `KYCStatus` when missing and marks PAN, Aadhaar, and registration as approved. The doctor profile KYC tab then shows those documents as Verified.

Django Admin remains available through `POST /api/auth/admin-session/`.
