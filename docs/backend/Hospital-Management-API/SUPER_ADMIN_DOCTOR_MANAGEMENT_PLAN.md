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

## Current system, kept as analysis

Registration today is `/auth/register/doctor-registration/` posting JSON to `POST /api/doctor/onboarding/phase1/`. The form collects personal details, PAN/Aadhaar numbers, medical registration number, council, and consents. It has no OTP step, no file uploads, no specialty, no address, and no education records.

Phase-1 creates `User` with `is_active=True`, `doctor.status=pending`, stub `GovernmentID` and `Registration`, and `kyc_completed=True` without files. Document upload APIs exist but require a logged-in doctor.

OTP login checks user, doctor group, and `User.is_active` only. Local completed phase-1 doctors are active and pending, so they can currently log in. `8899822510` is blocked because that user is inactive and has no doctor profile.

Local doctor data has no KYC files, no education rows, and no doctor addresses. Specialty is mostly default `General`. `Registration.valid_upto` already exists for license expiry and is unused.

## Phase 1: Registration and login analysis

Confirm sources of truth before coding:

- Application, document, KYC, and account-access statuses
- Duplicate keys: mobile, PAN, Aadhaar, medical registration number
- Mandatory files: PAN, Aadhaar, registration certificate, education certificates
- Login gate: approved and active account only
- Location: doctor professional address, not clinic address

## Phase 2: Registration improvements

Must add:

- Mobile OTP verification before registration is submitted
- Duplicate detection on mobile, PAN, Aadhaar, and medical registration number
- Flag possible duplicate identity or registration details for administrator review, even if the applicant changes mobile number
- Specialty selection from `SPECIALIZATION_CHOICES` / specialization master, not free text
- Primary specialization plus additional specializations
- Professional location: practice address, city, state, six-digit Indian pincode
- Optional primary clinic
- Multiple education records, each with qualification, institution, passing year, and certificate
- Medical council and registration number
- Unique application reference for tracking; existing `doctor.public_id` can serve unless a dedicated application number is added
- Save and resume for incomplete applications, secured by OTP
- Submission confirmation showing application reference and pending-review status

On submit:

- All mandatory details and documents are present
- Application status becomes submitted
- Account access remains blocked (`User.is_active=False`)
- Doctor cannot log in

Document rules:

- File type and size validation, reusing existing doctor upload limits
- Upload date and version
- File integrity and readability validation
- Re-upload support
- Previous versions preserved
- Registration certificate reviewed against the issuing council; file upload is not professional credential verification
- Store `Registration.valid_upto` when the certificate has an expiry

Privacy:

- Restrict sensitive document access
- Mask PAN/Aadhaar numbers in list views
- Never expose raw storage paths or public file URLs
- Record who viewed or downloaded sensitive documents
- Keep identity numbers and document contents out of application logs
- Define retention and deletion before production
- Encrypt sensitive document storage as part of the production privacy review

## Phase 3: Doctor list and live counts

Doctor module views:

- All Doctors
- Onboarding Applications
- KYC & Document Verification
- Pending Reviews
- Approved Doctors
- Rejected Applications
- Suspended / Deactivated

Live counts and filters:

- Doctors by city
- Doctors by pincode
- Doctors by primary specialty
- Doctors by city and specialty
- Pending applications by city
- Approved versus rejected applications by specialty
- Search by name, mobile, application reference, registration number

Counts use the locked statuses. Do not use `kyc_completed`.

## Phase 4: Doctor detail and document review

Dedicated review workspace:

- Application completeness
- Compliance checklist per document
- Secure preview and download through Super Admin APIs
- Review each education certificate separately
- Reviewer assignment
- Internal notes visible only to administrators
- Duplicate warning
- Review timeline
- Review SLA for applications waiting too long

Document access requires `doctor.view` or `doctor.verify_kyc`. Every sensitive view or download is audited.

## Phase 5: Resubmission workflow

- Request correction on specific fields or documents
- Document-specific rejection reasons
- Doctor resubmits without creating a second application
- Super Admin compares old and new document versions
- Resubmission history stays on the same application reference

Rejected onboarding stays blocked, with a clear rejection or resubmission path.

## Phase 6: Approval, rejection, and login enforcement

Doctor login eligibility:

1. Application submitted: account blocked
2. Documents under review: login remains blocked
3. Super Admin approves: backend writes canonical approval status and activates the account
4. Doctor logs in: OTP send and OTP verify both check approved account access before issuing JWT

Also:

- Frontend checks are not authorization
- Existing JWTs and refresh tokens must fail after suspend or deactivate; blacklist refresh tokens on suspend
- Approval writes application status, KYC status, `doctor.status`, `doctor.is_approved`, `User.status`, and `User.is_active` together
- Rejection writes rejected status, reason, and keeps login blocked
- Record reviewer, timestamps, and `BusinessAudit`
- Super Admin can delete a doctor registration request

## Later phases, after onboarding works

Phase 7: account lifecycle — suspend, reactivate, audit. Suspended / Deactivated list stays separate from pending applicants.

Phase 8: clinic associations and doctor support history.

Phase 9: doctor performance, diagnostic orders, reports, activity, last login.

High-priority lifecycle items that must not be forgotten after Phase 6:

- Registration renewal reminders
- Expired medical registration alerts
- Separate credential-validity policy: an approved doctor whose registration later expires is not permanently eligible

Medium later: doctor-initiated profile updates, clinic association management, support history.

## Implementation scope for the first build

Implement Phases 1-6 first. Phases 7-9 follow without delaying onboarding.

APIs stay in `superadmin` for Super Admin screens. Login stays in `account`. Doctor registration stays in `doctor`. Super Admin UI stays under `/super-admin-dashboard/doctors/` in lab-dashboard style.
