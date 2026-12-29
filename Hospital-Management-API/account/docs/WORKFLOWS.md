---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Workflows — account

## Shared staff OTP

Doctor, helpdesk, labadmin, and Super Admin use `send-otp/`, `verify-otp/`, and `refresh-token/`. OTP success returns JWT only.

## Super Admin Django Admin handoff

```mermaid
sequenceDiagram
  participant UI as BiggCareLogin
  participant OTP as StaffOTP
  participant Bridge as AdminSession
  participant Admin as DjangoAdmin

  UI->>OTP: SuperUser send and verify OTP
  OTP-->>UI: JWT role superadmin
  UI->>Bridge: POST /api/auth/admin-session/ with JWT
  Bridge->>Bridge: require active staff Super Admin principal
  Bridge-->>UI: Django session cookie
  UI->>Admin: redirect to Django origin /admin/
```

Doctor, helpdesk, and labadmin keep their current OTP response and redirects. They do not call `admin-session/`.

Local `127.0.0.1` frontend and API ports are same-site, so the existing Lax session cookie can follow the handoff. Production and UAT keep `SESSION_COOKIE_SAMESITE=Lax`. Development CORS lists explicit headers so the credentialed `admin-session` call can store that cookie.
