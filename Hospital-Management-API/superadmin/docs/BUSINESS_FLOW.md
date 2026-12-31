---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2027-01-01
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
7. Lab organisations are reviewed under `/super-admin-dashboard/labs/`. Approving a lab sets `APPROVED`, `is_verified`, and `onboarding_completed`, and activates lab-admin login. Order receiving stays off until Activate. Document review is a separate action from organisation approval. Super Admin View streams the stored media key `labs/organizations/<organization_id>/documents/<uuid><ext>` through the authenticated document API, and that key stays the same after an S3 move. Rejecting a lab disables lab-admin login. Deactivating an organisation or branch removes it from new-order routing and leaves existing assignments unchanged. Branch pricing, catalogue reference fields, pricing history, XLSX or CSV import, readiness checks, and branch address or operations edits stay on the branch detail page. Test offered is per-test availability. Can receive new orders is routing eligibility.
8. Patient growth is reviewed under `/super-admin-dashboard/patients/`. Super Admin counts unique `PatientAccount` rows, keeps family `PatientProfile` counts separate, and infers original acquisition from `created_by`. Unknown attribution stays unknown. Geography uses verified state, city, and pincode. Directory and detail show identity and acquisition fields only. Doctor-wise totals count doctor-created accounts. Clinic rows keep clinic-staff registrations separate from doctor-created patients mapped to a single clinic.
9. Diagnostic orders are monitored under `/super-admin-dashboard/orders/`. Mobile lookup sits at the top of the page. Super Admin identifies the patient, lists every order, and opens tracking. Order, routing, lab acceptance, collection, execution, and report delivery stay separate. The tracking page shows a factual support sentence, timeline from recorded timestamps, test-wise status, collection or visit, lab contact, and delivery events. Super Admin cannot edit status, reassign a lab, upload a report, or download clinical results.
10. Lab assignments and routing are monitored under `/super-admin-dashboard/assignments/`. Counts come from `RoutingRun`, not diagnostic orders. Assigned means a `RoutingLabOrderAssignment` winner exists. Lab accepted and rejected come from `LabOrderAssignment`. Historical pincode and location source come from the run. No-match reasons come from stored `no_match_summary` and reject snapshots. Super Admin cannot reroute, reassign, or edit eligibility.
11. Sample collection is monitored under `/super-admin-dashboard/collections/`. Home collections count `LabCollectionRequest` rows. Lab visits count `LabVisitAppointment` rows. Sample barcode, receipt, and rejection come from `LabSampleTracking`. Missing values stay `Not recorded`. Super Admin cannot assign a phlebotomist, collect, fail, confirm, check in, complete, or mark no-show.
12. Test execution and reports are monitored under `/super-admin-dashboard/reports/`. Executions count `LabOrderTestExecution` rows. Reports use the active `DiagnosticTestReport` head. Lifecycle, report `delivery_status`, and `LabReportDeliveryLog` status stay separate. Missing timestamps and failure reasons stay `Not recorded`. Super Admin cannot upload, correct, deliver, retry, or download reports.
13. Doctor performance is reviewed under `/super-admin-dashboard/doctor-performance/`. Completed consultations count terminal `ClinicalEncounter` rows, including standalone walk-ins. Prescribed investigations stay separate from EMR orders and expanded test lines. Tests completed by labs count `DiagnosticOrderTestLine` rows with `status=completed`. Selling value, doctor earning, lab payout, and platform earning use stored order-item snapshots. Conversion uses catalog and package items only. Medicines use finalized prescriptions. Login frequency stays `Not recorded`. Super Admin cannot change consultation, prescription, investigation, or order workflows.
14. Lab performance is reviewed under `/super-admin-dashboard/lab-performance/`. Stage counts stay separate: platform orders use `DiagnosticOrder.created_at`, assignments use `LabOrderAssignment.assigned_at`, and collection, report, and WhatsApp counts use their own timestamps. Business value, lab payable, and platform earnings reuse Monthly Revenue `evaluate()`. Doctor commission is a supporting snapshot sum. Collected amount and lab settlement paid stay `Not recorded`. Super Admin cannot change booking, routing, collection, report, or Monthly Revenue workflows.
15. Approve, reject, delete, and remove-from-platform actions show the API result. Approved doctors are deactivated rather than deleted, so clinical history stays. Versioned and legacy KYC files stream through authenticated APIs.
16. The KYC tab lists uploaded document names. Doctor detail shows every expected KYC item as Uploaded or Not uploaded, with View and Download for stored files.
17. Approval completeness means PAN, Aadhaar, and the medical registration certificate are present, either as current document versions or as the registration file fields. Education certificate, profile photo, and digital signature can be uploaded after the doctor logs in and do not block approval.
18. Approval creates `KYCStatus` when missing and marks PAN, Aadhaar, and registration as approved. The doctor profile KYC tab then shows those documents as Verified.

Django Admin remains available through `POST /api/auth/admin-session/`.
