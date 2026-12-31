# Super Admin Patient Growth Dashboard

Stage 1 turns the Super Admin Patient tab into a growth and acquisition dashboard.

## Locked decisions

- Count unique `PatientAccount` rows. Show family `PatientProfile` counts separately.
- Preserve original acquisition. First `created_by` and inferred source stay fixed.
- Unknown attribution stays unknown.
- Geography uses verified state, city, and pincode.
- Super Admin sees platform growth data, not clinical records.
- Doctor-wise and clinic-staff totals are mutually exclusive.
- Clinic rows keep `clinic_staff_added` separate from `doctor_mapped`.

## Attribution

Read-time source comes from `created_by`:

- Doctor profile: `doctor`
- Helpdesk profile: `clinic`
- Patient user, or null creator with stored `self`: `self`
- Anything else: `unknown`

A doctor-created patient maps to a clinic only when that doctor has exactly one clinic. That mapping is shown as `doctor_mapped` and is not added into doctor-wise totals a second time.

## Stage 1 APIs

- `GET /api/superadmin/patients/overview/`
- `GET /api/superadmin/patients/`
- `GET /api/superadmin/patients/<id>/`
- `GET /api/superadmin/patients/geography/`
- `GET /api/superadmin/patients/doctors/`
- `GET /api/superadmin/patients/doctors/<id>/`
- `GET /api/superadmin/patients/clinics/`

All routes require Super Admin JWT and `patient.view`.

## Out of scope

Stage 2 map, growth charts, registration-quality reports, CSV export, and patient suspend or deactivate.
