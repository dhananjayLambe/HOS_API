---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: draft
---

# API Reference — account

See [shared_docs](../../shared_docs/) for cross-app registries.

Staff OTP routes stay unchanged. Super Admin dashboard login uses JWT. `admin-session/` remains the Django Admin entry.

## Endpoint index

| Route | View | Auth | Source |
|---|---|---|---|
| `check-user-status/` | `CheckUserStatusView` | none | urls.py |
| `send-otp/` | `StaffSendOTPView` | none | urls.py |
| `verify-otp/` | `VerifyOTPStaffView` | none | urls.py |
| `refresh-token/` | `RefreshTokenStaffView` | none | urls.py |
| `resend-otp/` | `ResendOTPStaffView` | none | urls.py |
| `logout/` | `LogoutView` | none | urls.py |
| `admin-session/` | `AdminSessionView` | JWT | urls.py |

## `POST /api/auth/admin-session/`

Exchanges a staff JWT for a Django Admin session cookie.

- Authentication: Bearer JWT
- Allowed: `is_active=True`, `is_staff=True`, group `superadmin` or `admin`, and no doctor/labadmin/helpdesk/patient/clinic-admin group
- Success: `200` `{ "admin_path": "/admin/" }` and `Set-Cookie` for the Django session
- Denied: `403` `{ "error": "Super Admin access is required." }`
- Missing JWT: `401`

The browser must call the Django origin directly so the session cookie is stored for `/admin/`. Doctor, helpdesk, and labadmin OTP clients do not call this endpoint.
