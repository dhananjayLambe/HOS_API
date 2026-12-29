---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Architecture Decisions — account

Use ADR-NNN format per [adr-template.md](../../shared_docs/standards/adr-template.md).

## ADR-001: Product Super Admin uses staff OTP plus a Django session bridge

| Field | Value |
|---|---|
| Status | Accepted |
| Date | 2026-12-30 |
| Context | SuperUser already logs in with the shared staff OTP, but Django Admin at `/admin/` needs a session cookie and `is_staff`. Doctor, lab, and helpdesk login must stay unchanged. |
| Decision | Keep one `account.User` model. Create the product Super Admin with `ensure_super_admin`: `is_staff=True`, `is_superuser=False`, groups `superadmin` and `admin`, all model permissions. After SuperUser OTP, the UI calls `POST /api/auth/admin-session/` on the Django origin and then opens `/admin/`. |
| Alternatives | Separate admin user table; set `is_superuser=True`; reuse `/admin-dashboard`; proxy the session through Next.js. |
| Consequences | Existing `is_superuser` API bypasses stay unchanged. Other staff roles keep JWT-only login. The session cookie must be issued by Django, so the browser cannot use the Next `/api` rewrite for this handoff. Production and UAT session cookies stay `SameSite=Lax`. Local credentialed CORS uses explicit headers because wildcard CORS headers are rejected when cookies are included. |
| Migration Plan | Create the first product Super Admin with `ensure_super_admin`. `createsuperuser` remains break-glass. |
| References | Super Admin Account and Access Foundation plan; `account/docs/WORKFLOWS.md` |
