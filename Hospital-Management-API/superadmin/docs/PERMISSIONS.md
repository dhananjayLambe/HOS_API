---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-31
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

View, create, and update map to Django `view_*`, `add_*`, and `change_*` permissions. Custom actions are reserved until the owning module adds them.

Sidebar visibility, route checks, and APIs all use these keys. The API remains the security boundary.
