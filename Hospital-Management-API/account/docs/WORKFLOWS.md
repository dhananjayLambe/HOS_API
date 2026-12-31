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

## Super Admin dashboard login

```mermaid
sequenceDiagram
  participant UI as BiggCareLogin
  participant OTP as StaffOTP
  participant Dashboard as SuperAdminDashboard
  participant Session as SuperAdminMe

  UI->>OTP: SuperUser send and verify OTP
  OTP-->>UI: JWT role superadmin
  UI->>Dashboard: redirect to /super-admin-dashboard/
  Dashboard->>Session: GET /api/superadmin/me/ with JWT
  Session-->>Dashboard: permissions and landing_path
```

Doctor, helpdesk, and labadmin keep their current OTP response and redirects.

## Django Admin session bridge

`POST /api/auth/admin-session/` remains available when a Super Admin opens Django Admin at `/admin/`. The Next.js Super Admin dashboard does not call this endpoint.

The session cookie must be issued by Django, so the browser cannot use the Next `/api` rewrite for that handoff. Production and UAT keep `SESSION_COOKIE_SAMESITE=Lax`.
