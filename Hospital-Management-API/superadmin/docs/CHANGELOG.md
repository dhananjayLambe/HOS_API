---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2027-01-01
reviewed_by: —
status: draft
---

# Changelog — superadmin

## 2027-01-01

- Super Admin Lab Performance is a read-only dashboard for stage-wise operational counts and Monthly Revenue commercial totals
- Lab Performance reuses `lab_owner_metrics.evaluate()`. Stage counts stay separate from billable business value. Collected amount and settlement paid stay `Not recorded`
- Super Admin Doctor Performance is a read-only analytics module for completed consultations, diagnostic conversion, medicines, and adoption
- Completed consultations use terminal `ClinicalEncounter` rows. Conversion uses catalog and package `InvestigationItem` rows. Orders and test lines stay separate counts
- Doctor Performance now counts lab-completed EMR test lines and sums selling value, doctor earning, lab payout, and platform earning from stored order-item snapshots
- Super Admin Test Execution and Reports is a read-only monitoring module for executions, active reports, delivery logs, and exceptions
- Execution counts use `LabOrderTestExecution`. Report counts use active `DiagnosticTestReport` heads. Lifecycle, report `delivery_status`, and delivery-log status stay separate
- Connected overview `reports` to active reports that are not lifecycle-delivered, plus failed deliveries
- Super Admin Sample Collection is a read-only monitoring module for home collections, lab visits, sample tracking, lab performance, and exceptions
- Collection counts use `LabCollectionRequest` and `LabVisitAppointment`. Missing barcode, receipt, phlebotomist, and confirmed slot stay `Not recorded`
- Connected overview `collections` to open home collections plus unfinished visits
- Super Admin Lab Assignments and Routing is a read-only control room with overview, history, run detail, pincode coverage, lab stats, and exception queues
- Routing counts use `RoutingRun`. Lab acceptance uses `LabOrderAssignment`. No-match reasons come from stored snapshots and `no_match_summary`

## 2026-12-31

- Super Admin Orders is a read-only diagnostic control room with mobile lookup, tracking, lab monitoring, and pending-action queues
- Connected overview `diagnostic_orders` and `orders_awaiting_lab`
- Super Admin Patient tab now shows unique account growth, original acquisition, geography, doctor-wise, and clinic-wise counts
- Patient self-register writes `created_by` and `onboarding_source=self`. Helpdesk create writes `clinic`. Later profile adds keep original attribution.
- Connected overview `total_patients` to unique `PatientAccount` rows
- Super Admin lab document View streams the stored media key through the authenticated API so preview works when Django does not serve `/media/`
- Invalid lab list and pricing page values no longer return 500
- Catalogue sample type `None` is shown as empty on branch pricing
- Super Admin lab document View opens the stored media path so license files can be previewed for verification
- Super Admin lab document View now rejects unreadable PDF files instead of opening a blank viewer tab
- Super Admin lab document Verify and Reject clear the previous error and show the rejection note
- Super Admin branch pricing now shows category, department, and sample type, and search includes those fields
- Pricing history shows actor, time, and field-level changes
- Super Admin can edit branch address, hours, and collection settings without changing order receiving
- Added tests for document reject, reject login lock, invalid prices, cross-branch isolation, deactivate-to-routing, import file-hash mismatch, and branch updates
- Added Super Admin lab organisation, branch, approval, document, pricing, XLSX import, and readiness APIs
- Branch test pricing can be searched by test name or code
- Super Admin pricing import accepts `.xlsx` and `.csv` files
- Pricing import mismatch errors name the file branch and the selected branch
- Connected overview lab totals and queues to locked lab statuses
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
