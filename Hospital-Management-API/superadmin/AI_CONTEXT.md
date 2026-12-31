---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-31
reviewed_by: —
status: draft
---

# superadmin — AI Context

## Module Purpose

`superadmin` owns Super Admin dashboard APIs, the portal permission catalog, navigation, and the Overview contract. Login stays in `account`.

## Read First

- [docs/BUSINESS_FLOW.md](docs/BUSINESS_FLOW.md)
- [docs/API.md](docs/API.md)
- [docs/PERMISSIONS.md](docs/PERMISSIONS.md)
- [account/AI_CONTEXT.md](../account/AI_CONTEXT.md)

## Main Services

| Path | Role |
|---|---|
| `permissions/catalog.py` | Portal permission keys and Django mapping |
| `navigation.py` | Locked sidebar and permission filtering |
| `overview.py` | Overview contract. Patient totals count unique `PatientAccount` rows. Diagnostic orders count `DiagnosticOrder` rows. |
| `services/doctor_admin.py` | Doctor list, review, and approval |
| `services/clinic_admin.py` | Clinic list, approval, and access |
| `services/lab_admin.py` | Lab organisation, branch, pricing, import, and readiness |
| `services/patient_admin.py` | Patient growth, directory, geography, and acquisition |
| `services/order_admin.py` | Diagnostic order overview, lookup, tracking, lab monitoring, and pending queues |
| `services/routing_admin.py` | Routing overview, history, run detail, pincode coverage, lab stats, and exception queues |

## Important Models

This app has no models. It reads `account.User` permissions and domain model permissions owned by other apps.

## Business Rules AI Must Never Violate

- OTP and JWT login stay in `account`
- Backend permission checks are the security boundary
- Overview must not query unverified business statuses
- Unconnected metrics use `value: null` and `status: "not_connected"`
- Doctor overview metrics use locked application and KYC statuses, never `kyc_completed`
- Doctor, helpdesk, clinic admin, and labadmin cannot call Super Admin APIs
- Clinic overview metrics use locked `Clinic.status`, never clinic-admin KYA
- Lab overview metrics use locked `LabOrganization.registration_status` and unverified lab documents
- Lab approval does not enable order receiving
- Branch pricing history uses existing `BranchServicePricing` versions, not a second history table
- Branch address and operations edits must not change order-receiving flags
- Test offered is per-test availability; Can receive new orders is routing eligibility
- Lab document View streams the stored media key `labs/organizations/<organization_id>/documents/<uuid><ext>` through the authenticated Super Admin document API
- Patient Super Admin APIs count unique `PatientAccount` rows, infer original source from `created_by`, and never return clinical records
- Doctor-wise acquisition and clinic-staff acquisition stay mutually exclusive. Clinic `doctor_mapped` is not added into doctor-wise totals.
- Super Admin order APIs stay read-only, use `diagnostic_order.view`, keep status dimensions separate, and never return clinical report contents.
- Super Admin routing APIs stay read-only, use `routing.view`, count `RoutingRun` rows, take lab acceptance from `LabOrderAssignment`, and explain no-match from stored snapshots. Do not re-run eligibility or change the routing engine.

## Do Not

- Move staff OTP into `superadmin`
- Treat hidden sidebar items as authorization
- Return fake zeroes for unconnected metrics
- Reuse doctor or helpdesk patient list, search, or summary APIs for Super Admin
- Guess patient city or source from later consultations, clinic M2M, or street text
- Reuse lab, doctor, helpdesk, or support-trace order APIs for Super Admin
- Collapse order, routing, acceptance, execution, and report delivery into one status
