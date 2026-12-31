---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2027-01-01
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

## ADR-005: Super Admin lab approval, order receiving, and branch pricing stay separate

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Lab self-registration creates pending organisations. Pricing and readiness previously required terminal commands. |
| Decision | Super Admin lab APIs live in `superadmin`. Approve sets `APPROVED`, `is_verified`, `onboarding_completed`, and lab-admin login. Activate separately enables order receiving. Branch test pricing reuses `BranchServicePricing` validity versions. XLSX import reuses the existing importer. Readiness reuses `LabOnboardingValidator` after the `mrp` fix. |
| Alternatives | Treat approval as order activation; overwrite prices in place; add a second pricing history table. |
| Consequences | Super Admin can manage labs from `/super-admin-dashboard/labs/` without changing confirmed order snapshots or existing assignments. Explicit workbook `No` hides a priced test without deleting the row. |
| References | [SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md) |

## ADR-006: Super Admin branch edits stay separate from order receiving

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Super Admin could view branch address and operations but could not correct them. Pricing history showed prices without actor, time, or non-price changes. |
| Decision | `PATCH /api/superadmin/labs/branches/<id>/` updates address and operational fields only. Activate and Deactivate remain the only order-receiving controls. Pricing rows expose catalogue category, derived department, and sample type. History returns actor, timestamps, version diffs, and `BusinessAudit` change events. |
| Alternatives | Combine branch edits with Activate; store a second pricing history table; treat test availability as routing eligibility. |
| Consequences | Super Admin can correct branch operations without turning orders on. Test offered stays `BranchServicePricing.is_available`. Can receive new orders stays organisation and branch routing eligibility. |
| References | [SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md) |

## ADR-007: Super Admin lab documents open from the stored media key

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Super Admin could list lab documents but View opened a blank blob tab, so license files could not be checked during verification. Production `DEBUG=False` does not serve `/media/` from Django. |
| Decision | Keep `LabDocument.file` keys as `labs/organizations/<organization_id>/documents/<uuid><ext>`. Detail returns `storage_path` and `file_url`. View streams the same key through the authenticated Super Admin document API and previews the blob in page. |
| Alternatives | Open public `/media/` URLs; copy files into a second review folder; hard-code local disk paths. |
| Consequences | Super Admin can preview KYC files in development, UAT, and production. The same relative key remains valid after S3 storage is enabled. |
| References | [SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_LAB_MANAGEMENT_PLAN.md) |

## ADR-008: Super Admin patient growth uses original acquisition and unique accounts

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | The Patient tab was a placeholder, and registration writes left self-register without `created_by` while helpdesk creates were tagged as doctor. Super Admin needed growth counts without clinical records. |
| Decision | Count unique `PatientAccount` rows. Infer source at read time from `created_by`. Keep original creator and source immutable. Unknown stays unknown. Geography uses verified state, city, and pincode. Doctor-wise totals count only doctor-created accounts. Clinic rows split clinic-staff added from doctor-mapped single-clinic registrations. |
| Alternatives | Re-attribute from later consultations; count family profiles as patients; reuse doctor or helpdesk clinical patient APIs. |
| Consequences | Super Admin can see platform growth without clinical payloads. Old helpdesk-created rows tagged `doctor` still count as clinic staff. Historical rows are not rewritten. |
| References | [SUPER_ADMIN_PATIENT_GROWTH_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_PATIENT_GROWTH_PLAN.md) |

## ADR-009: Super Admin Orders is a read-only diagnostic control room

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-31 |
| Context | Orders was a placeholder. Support needed to answer where a test order is without editing lab workflow or exposing clinical results. |
| Decision | Super Admin monitors existing `DiagnosticOrder` and lab workflow records. Mobile lookup sits at the top of Orders. Multiple matching accounts require selection. Family profiles stay labelled. Lifecycle, routing, acceptance, execution, and report delivery stay separate. Timeline uses recorded timestamps. Overdue uses branch or catalog TAT. APIs use `diagnostic_order.view`. |
| Alternatives | Reuse lab or doctor order APIs; add a Super Admin status field; give helpdesk the same lookup. |
| Consequences | Support can track an order without clinical payloads. Status edits, reassignment, report download, and payment settlement stay out of this module. |
| References | [SUPER_ADMIN_ORDERS_CONTROL_ROOM_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_ORDERS_CONTROL_ROOM_PLAN.md) |

## ADR-010: Super Admin routing is a read-only control room over existing routing records

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2027-01-01 |
| Context | Lab Assignments and Routing was a placeholder. Support needed to see why a lab was selected or why routing found no lab, without changing the routing engine. |
| Decision | Count routing activity from `RoutingRun`. Treat `RoutingLabOrderAssignment` as the winner. Take lab acceptance from `LabOrderAssignment`. Keep historical pincode and location source on the run. Explain no-match from stored `no_match_summary` and reject snapshots. Keep explicit `BranchServiceArea` coverage separate from default-allow. APIs use `routing.view`. Phone is masked. |
| Alternatives | Count diagnostic orders; treat routing assignment status as lab acceptance; re-run eligibility; add reroute actions. |
| Consequences | Super Admin can inspect routing outcomes and stored failure reasons. Automatic reroute, reassignment, and eligibility edits stay out of this module. |
| References | [SUPER_ADMIN_ROUTING_CONTROL_ROOM_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_ROUTING_CONTROL_ROOM_PLAN.md) |

## ADR-011: Super Admin Sample Collection is read-only monitoring of existing records

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2027-01-01 |
| Context | Sample Collection was a placeholder. Super Admin needed to observe home collections, lab visits, and sample tracking without operating lab workflow. |
| Decision | Count home collections from `LabCollectionRequest` and lab visits from `LabVisitAppointment`. Show sample barcode, receipt, and rejection only from `LabSampleTracking`. Missing values stay `Not recorded`. APIs use `collection.view`. Phone is masked. |
| Alternatives | Count home-mode orders; infer lab receipt from `COLLECTED` or `CHECKED_IN`; add Super Admin collection actions. |
| Consequences | Super Admin can monitor collection progress across labs. Phlebotomist assignment, collect, fail, check-in, and sample receipt stay with Lab Admin. |
| References | [SUPER_ADMIN_COLLECTION_MONITORING_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_COLLECTION_MONITORING_PLAN.md) |

## ADR-012: Super Admin Test Execution and Reports is read-only monitoring of existing records

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2027-01-01 |
| Context | Test Execution and Reports was a placeholder. Super Admin needed to observe executions, active reports, artifacts, and delivery logs without operating lab report workflow. |
| Decision | Count executions from `LabOrderTestExecution`. Count reports from the domain active-head rule. Keep report lifecycle, report `delivery_status`, and `LabReportDeliveryLog` status separate. Show missing timestamps and failure reasons as `Not recorded`. APIs use `report.view`. Phone and recipient are masked. Clinical contents, file URLs, and delivery-log `metadata` stay out of the payload. |
| Alternatives | Count test lines as executions; reuse lab report presenters; infer execution progress from report status; add Super Admin upload, delivery, or download actions. |
| Consequences | Super Admin can monitor report operations across labs. Upload, correction, delivery, retry, and download stay with Lab Admin. |
| References | [SUPER_ADMIN_TEST_EXECUTION_REPORTS_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_TEST_EXECUTION_REPORTS_PLAN.md) |

## ADR-013: Super Admin Doctor Performance is read-only analytics of existing EMR and diagnostic records

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2027-01-01 |
| Context | Doctor Performance was a placeholder. Super Admin needed to observe consultation activity, diagnostic conversion, medicine prescribing, and adoption without changing doctor workflows. Appointment-first reporting would miss almost all current OPD work. |
| Decision | Count completed consultations from terminal `ClinicalEncounter` rows, including standalone walk-ins. Keep prescribed investigations, EMR orders, expanded test lines, and lab-completed test lines as separate counts. Convert catalog and package items only when `diagnostic_order_item` points at a non-deleted item on a non-cancelled order. Count lab completion from `DiagnosticOrderTestLine.status=completed`. Sum selling value and earnings from non-deleted order-item snapshots on non-cancelled EMR orders. Count medicines from finalized prescriptions and non-deleted lines. Active days and last activity use Django `TIME_ZONE`. APIs use `doctor_performance.view`. Login frequency stays `Not recorded`. |
| Alternatives | Count appointments as completed visits; treat `in_consultation` as completed; use `InvestigationStatus.ordered`; convert custom investigations; count expanded package test lines as conversion grain; use order `completed` or `LabOrderTestExecution` for lab completion; use `DiagnosticOrder.final_amount` for selling value; add Super Admin clinical drill-down. |
| Consequences | Super Admin can compare doctor EMR activity, lab completion, diagnostic conversion, and recorded rupee snapshots from existing records. Consultation, prescription, investigation, and order writers stay unchanged. |
| References | [SUPER_ADMIN_DOCTOR_PERFORMANCE_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_DOCTOR_PERFORMANCE_PLAN.md) |

## ADR-014: Super Admin Lab Performance reuses Monthly Revenue and keeps stage counts separate

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2027-01-01 |
| Context | Lab Performance was a placeholder. Super Admin needed stage-wise operational counts and commercial totals without inventing a second billable-revenue formula or changing lab workflows. |
| Decision | Reuse `lab_owner_metrics.evaluate()` for business value, lab payable, and platform earnings on a Super Admin assignment queryset. Keep stage counts separate: platform receipt uses `DiagnosticOrder.created_at`, assignments use `assigned_at`, and collection, report, and WhatsApp counts use their own timestamps. Doctor commission sums `doctor_earning_snapshot` on the same billable items. Collected amount and settlement paid stay `Not recorded`. APIs use `lab_performance.view`. Overview `lab_orders` and `lab_turnaround` stay `not_connected`. |
| Alternatives | Call Lab Admin Monthly Revenue HTTP APIs; reuse Doctor Performance rupee rules; use `DiagnosticOrder.final_amount` or live branch prices; treat report-ready unassigned orders as Monthly Revenue; collapse later stages into earlier ones. |
| Consequences | Super Admin can compare lab operations and billable commercial exposure from existing records. Booking, routing, report, settlement, and Lab Admin Monthly Revenue stay unchanged. |
| References | [SUPER_ADMIN_LAB_PERFORMANCE_PLAN.md](../../../docs/backend/Hospital-Management-API/SUPER_ADMIN_LAB_PERFORMANCE_PLAN.md) |
