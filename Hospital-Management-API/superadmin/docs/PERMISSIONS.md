---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2027-01-01
reviewed_by: —
status: draft
---

# Permissions — superadmin

Portal keys use `resource.action`.

| Action | Example |
|---|---|
| View | `doctor.view` |
| Create | `doctor.create` |
| Update | `doctor.update` |
| Approve | `doctor.approve` |
| Verify KYC | `doctor.verify_kyc` |
| Suspend | `doctor.suspend` |
| Clinic view | `clinic.view` |
| Clinic approve | `clinic.approve` |
| Clinic suspend | `clinic.suspend` |
| Lab view | `lab.view` |
| Lab approve | `lab.approve` |
| Lab verify KYC | `lab.verify_kyc` |
| Lab suspend | `lab.suspend` |
| Lab update | `lab.update` |
| Patient view | `patient.view` |
| Diagnostic order view | `diagnostic_order.view` |
| Routing view | `routing.view` |
| Collection view | `collection.view` |
| Report view | `report.view` |
| Doctor performance view | `doctor_performance.view` |
| Lab performance view | `lab_performance.view` |

View, create, and update map to Django `view_*`, `add_*`, and `change_*` permissions. Custom actions are reserved until the owning module adds them.

Sidebar visibility, route checks, and APIs all use these keys. The API remains the security boundary.
