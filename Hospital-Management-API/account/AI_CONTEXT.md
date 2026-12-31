---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: draft
---

# AI_CONTEXT — account

## Module Purpose

`account` owns the shared staff `User` model and OTP login for doctor, helpdesk, labadmin, and Super Admin.

## Read First

- `docs/README.md`
- `docs/BUSINESS_FLOW.md`
- `docs/WORKFLOWS.md`
- [shared_docs/glossary/healthcare_terms.md](../shared_docs/glossary/healthcare_terms.md)
- [shared_docs/INVARIANTS.md](../shared_docs/INVARIANTS.md)

## Main Services

- `account/services/business_id_service.py`
- `account/services/super_admin_service.py`

## Important Models

- `account.User` (`username` is the staff mobile number)

## Business Rules AI Must Never Violate

- One phone stays one staff role
- Helpdesk and labadmin OTP views and redirects stay unchanged unless a later plan says otherwise
- Doctor OTP send, OTP verify, and JWT refresh require approved account access before issuing tokens
- Product Super Admin is `is_staff=True` and `is_superuser=False`
- Public Super Admin self-registration stays closed
- Django Admin session cookies are issued by Django, not by the Next.js `/api` rewrite

## Common Extension Points

- Staff OTP remains in `account/api/views.py`
- Super Admin account creation stays in `ensure_super_admin`
- Super Admin dashboard APIs belong in `superadmin`. Django Admin stays available for maintenance

## Do Not

- Duplicate status definitions — use [shared_docs/status_registry.md](../shared_docs/status_registry.md)
- Modify entities owned by other apps — see [shared_docs/ownership.md](../shared_docs/ownership.md)
- Set `is_staff` on doctor, labadmin, or helpdesk users as part of Super Admin work
- Loosen production session cookie settings for the Super Admin handoff
