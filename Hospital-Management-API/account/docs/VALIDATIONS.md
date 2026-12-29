---
owner: account-team
module: account
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: approved
---

# Validations — account

Document input and business validations here as they are implemented.

## Super Admin account

- Phone must match the staff OTP rule: 10 to 15 digits
- First name and last name are required
- A phone already used by doctor, labadmin, helpdesk, helpdesk_admin, patient, or clinic_admin is refused
- `admin-session/` requires an active staff Super Admin principal

See [shared_docs/ERRORS.md](../../shared_docs/ERRORS.md) for standard error codes.
