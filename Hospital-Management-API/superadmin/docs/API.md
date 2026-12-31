---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-31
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
| `GET overview/` | Overview contract. Doctor totals and queues use locked onboarding statuses. |
| `GET modules/<module>/` | Module access check; `403` without permission. Doctors and clinics return `implemented`. |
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

Unconnected overview metrics still return `value: null` and `status: "not_connected"`. Doctor metrics use `status: "connected"` and locked application/KYC statuses, not `kyc_completed`. Clinic approval queue uses `Clinic.status=pending`.
