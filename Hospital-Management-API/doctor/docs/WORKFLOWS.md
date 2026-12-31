---
owner: doctor-team
module: doctor
version: 1.0
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Workflows — doctor

## KYC onboarding

```mermaid
flowchart LR
    Register[Phase 1 registration with Aadhaar, PAN, and registration files] --> Review[Super Admin verification]
    Review --> Approve[Approval]
    Approve --> Active[Doctor login]
    Active --> ProfileKYC[Profile KYC shows the registration files]
```

Phase 1 registration collects Aadhaar and PAN numbers with the matching files, plus the medical registration number, council, and registration certificate. Those files are saved on `GovernmentID` and `Registration`. Optional `clinic_id` is saved on `doctor.clinics`. Super Admin review lists the same files. Approval creates or updates `KYCStatus` and marks PAN, Aadhaar, and registration as approved. Already approved doctors who were missing that row receive one from migration `0035_kycstatus_digital_signature_max_length`. After approval and login, the doctor profile KYC page reads those stored files and shows those three documents as Verified. The doctor can upload a PNG digital signature from the same page without opening the rest of the KYC card for edit. The profile Clinic tab shows the linked clinic as read-only. Clinic choice happens during registration. If no clinic is associated, the dashboard cannot load clinic-scoped data.

## OPD check-in / check-out

```mermaid
sequenceDiagram
    participant Doctor
    participant DocAPI as doctor API
    participant Queue as queue_management

    Doctor->>DocAPI: OPD check-in
    DocAPI->>DocAPI: Update OPD status
    DocAPI->>Queue: Sync queue state
    Doctor->>DocAPI: OPD check-out
    DocAPI->>Queue: Update availability
```

## Scheduling

Working hours + leaves + rules → consumed by appointments for slot generation.

See [appointments/docs/WORKFLOWS.md](../../appointments/docs/WORKFLOWS.md).

## Dashboard

`/api/v1/doctors/` — summary metrics for doctor dashboard UI.
