# Super Admin Clinic Management

Clinic approval, clinic-admin KYA, and clinic access stay separate.

## Locked statuses

- Clinic approval: `Clinic.status` (`pending`, `approved`, `rejected`) with `is_approved` and `rejection_reason`
- Clinic admin KYA: `ClinicAdminProfile.kya_completed`, `kya_verified`, `approval_date`
- Clinic access: `Clinic.access_status` (`active`, `inactive`)

Approving a clinic does not verify clinic-admin KYA. Deactivating access does not change clinic approval.

## Transitions

- Pending to approved. This also sets `is_approved`, `kyc_completed`, and `kyc_verified`. `is_featured` stays unchanged.
- Pending to rejected, with a required reason
- Approved inactive access to active access
- Approved active access to inactive access, with a required reason

Rejected clinics cannot be returned to pending in this phase. Repeated or invalid transitions return 400.

## Login

Clinic-admin login requires approved clinic status, active access, verified KYA, and an active user.

Existing clinics with a KYA-verified admin were backfilled as approved and access-active.

## APIs

Super Admin clinic APIs live under `/api/superadmin/clinics/`.
