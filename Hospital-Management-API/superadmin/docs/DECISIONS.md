---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: draft
---

# Architecture Decisions — superadmin

## ADR-001: Super Admin portal uses JWT and a dedicated Next.js dashboard

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-30 |
| Context | Super Admin needs an operational portal that can grow beyond Django model screens. Login already works through staff OTP in `account`. |
| Decision | Keep login in `account`. Put Super Admin APIs in `superadmin`. Land SuperUser on `/super-admin-dashboard/`. Keep Django Admin at `/admin/` for maintenance. Use portal permission keys for API, sidebar, and route checks. |
| Alternatives | Restyle Django Admin as the Super Admin UI; keep the Django session bridge on the SuperUser login path. |
| Consequences | The Next.js dashboard uses JWT like lab-dashboard. `admin-session/` remains available for Django Admin only. |
| References | [SUPER_ADMIN_DASHBOARD_FOUNDATION_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_DASHBOARD_FOUNDATION_PLAN.md) |

## ADR-002: Doctor onboarding review uses locked statuses and authenticated document streaming

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-30 |
| Context | Super Admin must review doctor applications before login. Earlier overview metrics could not query unverified statuses. |
| Decision | Use separate application, document, KYC, and account-access statuses. Super Admin doctor APIs live in `superadmin`. Documents stream through authenticated APIs. Approval writes all canonical statuses together and activates the account. |
| Alternatives | Keep one Approved/Pending field; expose media URLs; let the frontend decide login eligibility. |
| Consequences | Overview doctor metrics can now query locked statuses. Login stays in `account` and checks account access before OTP and JWT. |
| References | [SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md) |

## ADR-003: Approved doctors are deactivated, and legacy KYC files stay reviewable

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-30 |
| Context | Existing doctors were backfilled as approved with no `DoctorDocumentVersion` rows. Delete was blocked for approved active doctors, and the KYC card only rendered versioned files. |
| Decision | Remove an approved doctor by setting `account_access_status=deactivated` and `User.is_active=False`. Keep delete for registration requests. List and stream legacy FileFields through authenticated Super Admin APIs. Show the API error beside approve, reject, and remove. |
| Alternatives | Hard-delete approved doctors; expose public media URLs; require every legacy doctor to re-upload before review. |
| Consequences | Clinical history remains after removal. Super Admin can preview older PAN, Aadhaar, registration, education, photo, and signature files. Approval completeness is PAN, Aadhaar, and registration certificate; education, photo, and signature can be uploaded after login. |
| References | [SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_DOCTOR_MANAGEMENT_PLAN.md) |

## ADR-004: Clinic approval, admin KYA, and clinic access stay separate

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Approving a clinic admin is not the same as approving a clinic. Existing clinic-admin login checked KYA only. |
| Decision | Super Admin clinic APIs live in `superadmin`. Reuse `Clinic.status`, `is_approved`, and `rejection_reason`. Add clinic access and reviewer fields. Login requires approved clinic status, active access, and verified KYA. |
| Alternatives | Treat clinic-admin KYA approval as clinic approval; store access only on `User.is_active`. |
| Consequences | Super Admin can approve or reject clinics and activate or deactivate access without changing clinic-admin KYA. Approving a clinic sets `is_approved`, `kyc_completed`, and `kyc_verified`. Existing KYA-verified clinics were backfilled as approved and access-active. |
| References | [SUPER_ADMIN_CLINIC_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_CLINIC_MANAGEMENT_PLAN.md) |
