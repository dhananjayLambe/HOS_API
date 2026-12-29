---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Services — account

| Module | Responsibility |
|---|---|
| `account/services/business_id_service.py` | Allocates business IDs such as clinic, doctor, and patient identifiers |
| `account/services/super_admin_service.py` | Creates or refreshes the product Super Admin staff user, groups, and model permissions |

## `ensure_super_admin`

Inputs: phone, first name, last name, optional email.

- Phone must be 10 to 15 digits
- Existing doctor, labadmin, helpdesk, helpdesk_admin, patient, or clinic_admin phones are refused
- Same phone is idempotent
- Sets `is_active=True`, `is_staff=True`, `is_superuser=False`
- Adds groups `superadmin` and `admin`
- Assigns all current model permissions
- Does not print or store OTPs

CLI: `python manage.py ensure_super_admin --phone ... --first-name ... --last-name ...`
