---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2027-01-01
reviewed_by: —
status: draft
---

# API Reference — superadmin

Base: `/api/superadmin/`

All routes require a staff Super Admin JWT.

| Route | Purpose |
|---|---|
| `GET me/` | Identity, role, portal permissions, `landing_path` |
| `GET navigation/` | Sidebar groups filtered by permission |
| `GET overview/` | Overview contract. Doctor totals and queues use locked onboarding statuses. `total_patients` is the unique `PatientAccount` count. `diagnostic_orders` is the `DiagnosticOrder` count. `orders_awaiting_lab` is assignments still `PENDING`. `collections` is open home collections plus unfinished visits. `reports` is active reports that are not lifecycle-delivered, plus failed deliveries. |
| `GET modules/<module>/` | Module access check; `403` without permission. Doctors, clinics, labs, patients, orders, assignments, collections, reports, doctor-performance, and lab-performance return `implemented`. |
| `GET lab-performance/overview/` | Stage-wise operational counts from platform receipt through WhatsApp send, plus Monthly Revenue business value, lab payable, and platform earnings. Collected amount and settlement paid stay `Not recorded`. |
| `GET lab-performance/trends/` | Daily platform orders, assignments, reports ready, WhatsApp logs, business value, lab payable, and platform earnings. Date bases are stated. |
| `GET lab-performance/labs/` | Lab comparison from assigned work. Unassigned platform orders stay on the overview funnel. |
| `GET lab-performance/labs/<id>/` | One lab's stage counts, financials, branches, and trends. |
| `GET lab-performance/branches/` | Branch comparison attributed by `lab_branch`. |
| `GET lab-performance/branches/<id>/` | One branch's stage counts, financials, and trends. |
| `GET lab-performance/orders/` | Assigned order rows without patient identifiers. Amounts are billable commercial exposure. |
| `GET lab-performance/financials/` | Monthly Revenue totals, doctor commission, test and package billable rows, and lab or branch breakdown. |
| `GET lab-performance/exceptions/` | Unassigned platform orders, missing snapshots, split mismatches, incomplete packages, and failed delivery. |
| `GET lab-performance/filters/` | Lab, branch, status, source, collection mode, and period options. |
| `GET doctor-performance/overview/` | Completed consultations, prescribed tests, EMR orders, lab-completed test lines, rupee snapshots, medicines, conversion, and adoption from existing records. Selected period and metric definitions are stated. |
| `GET doctor-performance/trends/` | Daily completed consultations, prescribed tests, generated orders, lab-completed test lines, ordered selling value, and medicines for the selected period. |
| `GET doctor-performance/doctors/` | Doctor-wise consultations, tests advised, tests completed, orders generated, medicines, conversion, rupee snapshots, active days, and last activity. |
| `GET doctor-performance/doctors/<id>/` | One doctor's activity breakdown, including lab completion and rupee snapshots. No clinical notes, diagnosis, or medicine instructions. |
| `GET doctor-performance/filters/` | Doctor, clinic, specialty, and period options. |
| `GET reports/overview/` | Execution, active report, report delivery_status, and delivery-log counts from existing records. Date fields are stated. |
| `GET reports/executions/` | Test execution list from `LabOrderTestExecution`. Phone is masked. Missing timestamps stay `Not recorded`. |
| `GET reports/executions/<id>/` | One execution with stored timestamps and separate report lifecycle and delivery status |
| `GET reports/` | Active report heads. Lifecycle and `delivery_status` stay separate. No clinical contents or file URLs. |
| `GET reports/<id>/` | One report with revision lineage, primary artifact presence, and masked delivery logs |
| `GET reports/deliveries/` | Delivery history from `LabReportDeliveryLog`. Recipient is masked. `metadata` is omitted. |
| `GET reports/exceptions/` | Execution without report, pending upload, ready without primary artifact, failed delivery, and missing timestamps |
| `GET collections/overview/` | Home collection, lab visit, and sample tracking counts from existing records. Date fields are stated. |
| `GET collections/home/` | Home collection list from `LabCollectionRequest`. Phone is masked. |
| `GET collections/home/<id>/` | One home collection with stored timestamps, missing values as `Not recorded`, and sample rows |
| `GET collections/visits/` | Lab visit list from `LabVisitAppointment`. Phone is masked. |
| `GET collections/visits/<id>/` | One lab visit with stored timestamps and sample rows |
| `GET collections/samples/` | Per-test sample tracking. Missing barcode, receipt, or rejection stay `Not recorded`. |
| `GET collections/labs/` | Lab and branch collection and visit stats |
| `GET collections/labs/<id>/` | One laboratory's collection and visit stats |
| `GET collections/exceptions/` | Pending, failed, delayed, no-show, missing updates, and sample not recorded |
| `GET assignments/overview/` | Routing request, assigned, no-match, failed, lab acceptance, and stored no-match reason counts from routing records |
| `GET assignments/runs/` | Routing history. Each row is one `RoutingRun`. Phone is masked. |
| `GET assignments/runs/<id>/` | Ranking, decision scores, stored reject reasons, events, routing winner, and separate lab acceptance |
| `GET assignments/pincodes/` | Historical pincode counts from `RoutingRun.resolved_pincode` |
| `GET assignments/pincodes/<code>/` | Explicit coverage, default-allow branches, historical snapshots, and no-match reasons |
| `GET assignments/labs/` | Lab and branch routing stats. Accepted and rejected use `LabOrderAssignment`. |
| `GET assignments/labs/<id>/` | One laboratory's routing stats and selected runs |
| `GET assignments/exceptions/` | No-match with reasons, failed runs, lab rejection without reroute, missing pincode, and routing not started |
| `GET orders/overview/` | Overlapping diagnostic order counts, collection and report states, and lab summary |
| `GET orders/` | Order directory with search and operational filters. Identity and status dimensions only. |
| `GET orders/lookup/` | Patient mobile lookup. Multiple accounts require `account_id`. Family profile orders stay labelled. |
| `GET orders/pending-actions/` | Pending operational queues such as awaiting lab acceptance, overdue reports, and partial orders |
| `GET orders/labs/` | Lab-wise order monitoring with branch counts and average turnaround hours |
| `GET orders/labs/<id>/` | One laboratory's order monitoring and filtered order list |
| `GET orders/<id>/` | Support tracking: sentence, timeline, tests, collection, lab contact, and delivery events. No clinical report contents. |
| `GET patients/overview/` | Unique patient accounts, family profiles, mutually exclusive acquisition buckets, active/inactive, and top cities |
| `GET patients/` | Patient directory with search and source, city, pincode, and active filters. Identity and acquisition fields only. |
| `GET patients/<id>/` | Patient identity, original creator, and family profiles. No clinical records. |
| `GET patients/geography/` | State, city, and pincode counts with source split from verified address fields |
| `GET patients/doctors/` | Doctor-wise original acquisition counts |
| `GET patients/doctors/<id>/` | Patient accounts originally created by that doctor |
| `GET patients/clinics/` | Clinic-staff added and doctor-mapped counts kept separate |
| `GET labs/` | Lab organisation list, live counts, search, city/pincode filters, approval and order-receiving filters |
| `GET labs/<id>/` | Organisation detail, documents, branches, admin, and operational pricing counts. Each document includes `storage_path` and `file_url` from the stored media key. |
| `POST labs/<id>/approve/` | Approve a pending lab. Sets `APPROVED`, `is_verified`, `onboarding_completed`, reviewer fields, and lab-admin login. Does not enable order receiving. |
| `POST labs/<id>/reject/` | Reject a pending lab. Requires `reason`. |
| `POST labs/<id>/activate/` | Enable organisation order receiving after approval |
| `POST labs/<id>/deactivate/` | Disable organisation order receiving. Requires `reason`. Existing orders stay unchanged. |
| `GET labs/<id>/documents/<document_id>/` | Authenticated preview or download of a lab document from the stored media key. Missing files return `404`. |
| `POST labs/<id>/documents/<document_id>/review/` | Verify or reject a lab document |
| `GET labs/branches/` | Branch list with organisation, city, and pincode |
| `GET labs/branches/<id>/` | Branch detail, address, hours, collection settings, operational status, and pricing counts |
| `PATCH labs/branches/<id>/` | Update branch address and operational fields. Does not change order-receiving flags. |
| `POST labs/branches/<id>/activate/` | Enable branch order receiving after organisation approval |
| `POST labs/branches/<id>/deactivate/` | Disable branch order receiving. Requires `reason`. |
| `GET labs/branches/<id>/pricing/` | Full catalogue with priced, missing, unavailable, and expired tests. Each row includes category, department, and sample type. `search` matches test name, code, category, department, or sample type. |
| `POST labs/branches/<id>/pricing/` | Add or edit a branch test price. Selling or cost changes create a new active version. Invalid selling or cost prices are rejected. |
| `GET labs/branches/<id>/pricing/<service_id>/history/` | Historical pricing versions with actor, time, and field-level changes, plus the pricing change log |
| `GET labs/branches/<id>/pricing/template/` | Download the branch XLSX pricing template |
| `POST labs/branches/<id>/pricing/preview/` | Dry-run a branch XLSX workbook or CSV pricing file |
| `POST labs/branches/<id>/pricing/import/` | Confirm a previewed workbook or CSV import |
| `POST labs/branches/<id>/readiness/` | Run `LabOnboardingValidator` for a pincode, tests, and collection mode |
| `GET clinics/` | Clinic list, live counts, search, city/pincode filters, approval and access filters |
| `GET clinics/<id>/` | Clinic detail, address, profile, administrator, KYA, approval, and access |
| `POST clinics/<id>/approve/` | Approve a pending clinic. Sets `is_approved`, `kyc_completed`, and `kyc_verified`. Does not verify clinic-admin KYA or feature the clinic. |
| `POST clinics/<id>/reject/` | Reject a pending clinic. Requires `reason`. |
| `POST clinics/<id>/activate/` | Activate access for an approved clinic |
| `POST clinics/<id>/deactivate/` | Deactivate access for an approved clinic. Requires `reason`. Approval stays unchanged. |
| `GET doctors/` | Doctor list, live counts, search, city/pincode/specialty filters, and uploaded document names |
| `GET doctors/counts/` | Live doctor counts |
| `GET doctors/<id>/` | Doctor detail, review workspace payload, uploaded files, and document checklist |
| `DELETE doctors/<id>/` | Delete a registration request that is not approved |
| `GET doctors/<id>/documents/<document_id>/` | Authenticated preview or download of a versioned file |
| `GET doctors/<id>/legacy-documents/<kind>/` | Authenticated preview or download of a legacy KYC file |
| `GET doctors/<id>/membership-documents/<membership_id>/` | Authenticated preview or download of a membership certificate |
| `POST doctors/<id>/deactivate/` | Remove an approved doctor from the platform |
| `POST doctors/<id>/notes/` | Internal review note |
| `POST doctors/<id>/assign/` | Assign reviewer |
| `POST doctors/<id>/documents/<document_id>/review/` | Verify or reject a document |
| `POST doctors/<id>/correction/` | Request correction |
| `POST doctors/<id>/approve/` | Canonical approval and account activation. Requires PAN, Aadhaar, and registration certificate. Education, photo, and signature are not required. Creates `KYCStatus` if needed and marks PAN, Aadhaar, and registration as approved. |
| `POST doctors/<id>/reject/` | Reject and keep login blocked |

Unconnected overview metrics still return `value: null` and `status: "not_connected"`. Doctor metrics use `status: "connected"` and locked application/KYC statuses, not `kyc_completed`. Clinic approval queue uses `Clinic.status=pending`. Lab totals and queues use `LabOrganization.registration_status` and unverified `LabDocument` rows. Patient overview `total_patients` uses unique `PatientAccount` rows. Diagnostic order overview `diagnostic_orders` uses `DiagnosticOrder` rows. Queue `orders_awaiting_lab` uses `LabOrderAssignment` rows still `PENDING`. Queue `reports` uses active `DiagnosticTestReport` heads that are not lifecycle-delivered, plus failed deliveries.
