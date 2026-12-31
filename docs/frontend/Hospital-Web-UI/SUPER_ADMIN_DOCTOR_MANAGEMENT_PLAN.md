# Super Admin Doctor Management

Locked onboarding flow:

1. Doctor registration
2. Document submission
3. Super Admin verification
4. Approval
5. Doctor login

Non-negotiable before onboarding real doctors:

1. Mandatory document submission before application completion
2. Secure KYC review with version history and administrator audit
3. Backend-enforced approval before doctor login

Because BiggCare AI operates in India, identity-document collection, professional credential verification, privacy, and retention must be reviewed against applicable Indian requirements before production onboarding. Do not assume collecting a full Aadhaar number and image is automatically appropriate. Support legally acceptable masked Aadhaar or alternative identity evidence if that review requires it.

Photo and digital signature remain later profile items.

## Locked statuses

Do not represent onboarding with one generic Approved/Pending field. Keep these separate:

- **Application status:** draft, submitted, correction_requested, resubmitted, approved, rejected
- **Document verification status:** missing, uploaded, under_review, verified, rejected, reupload_required
- **Overall KYC status:** incomplete, pending_review, verified, failed
- **Account access status:** blocked, active, suspended, deactivated

Login uses account access status. Approval writes application, KYC, and account access together.

## Phase 2: Registration improvements

The doctor registration screen at `/auth/register/doctor-registration/` must collect OTP-verified mobile, specialty from the master list, professional address, multiple education records, and mandatory PAN, Aadhaar, registration, and education files. Save and resume is OTP-secured. Submission shows the application reference and pending-review status. Login stays blocked until Super Admin approval.

## Phase 3: Doctor list and live counts

`/super-admin-dashboard/doctors/` provides:

- All Doctors
- Onboarding Applications
- KYC & Document Verification
- Pending Reviews
- Approved Doctors
- Rejected Applications
- Suspended / Deactivated

Live counts and filters cover city, pincode, specialty, and search by name, mobile, application reference, and registration number.

## Phase 4: Doctor detail and document review

`/super-admin-dashboard/doctors/[id]/` is the review workspace: completeness checklist, secure preview and download, per-document verification, reviewer assignment, internal notes, duplicate warning, timeline, and SLA overdue state.

## Phase 5: Resubmission workflow

Super Admin can request correction. The doctor resubmits on the same application reference. The workspace shows previous and current document versions.

## Phase 6: Approval, rejection, and login enforcement

Approve and reject are backend actions. Delete is available for a registration request. Doctor login remains blocked until approval. Frontend checks are not authorization.

## Implementation scope for the first build

Implement Phases 1-6 first. Super Admin UI stays under `/super-admin-dashboard/doctors/` in lab-dashboard style.
