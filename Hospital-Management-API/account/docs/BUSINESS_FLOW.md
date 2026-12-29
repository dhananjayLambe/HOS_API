---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Business Flow — account

## Purpose

Django app `account` owns the shared staff `User` model and OTP login used by doctor, helpdesk, labadmin, and Super Admin. See [ownership.md](../../shared_docs/ownership.md) for entity ownership.

## Code layout

| Area | Location |
|---|---|
| Models | `account/models.py` |
| API | `account/api/` |
| Services | `account/services/business_id_service.py`, `account/services/super_admin_service.py` |
| Commands | `account/management/commands/ensure_super_admin.py` |
| Signals | _none_ |

## Staff roles

| Role | How the account is created | Login | After login |
|---|---|---|---|
| doctor | Phase-1 registration, group `doctor` | Shared OTP | `/doctor-dashboard` |
| helpdesk | `create_helpdesk_user`, group `helpdesk` | Shared OTP | `/helpdesk/queue` |
| labadmin | Lab registration, group `labadmin` | Shared OTP after `LabUser` exists | `/lab-dashboard` |
| Super Admin | `ensure_super_admin` command | Shared OTP with role `superadmin` | Django Admin `/admin/` via `admin-session/` |

Public Super Admin self-registration stays closed.

## Super Admin account

One phone stays one role. `ensure_super_admin` refuses a mobile already used by doctor, lab, helpdesk, patient, or clinic-admin.

The product Super Admin user has:

- `username` = mobile
- `is_active=True`, `is_staff=True`, `is_superuser=False`
- groups `superadmin` and `admin`
- all current Django model permissions
- unusable password

`createsuperuser` remains a break-glass path.

## Integration

See [DEPENDENCIES.md](../../shared_docs/DEPENDENCIES.md#account) and [account/AI_CONTEXT.md](../AI_CONTEXT.md).

## API base path

`main/urls.py` maps `/api/auth/` to `account.api.urls`. Django Admin stays at `/admin/`.
