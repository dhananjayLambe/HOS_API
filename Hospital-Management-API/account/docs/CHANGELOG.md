---
owner: account-team
module: account
version: 1.1
last_updated: 2026-12-30
reviewed_by: —
status: approved
---

# Changelog — account

## 2026-12-30

- Added `ensure_super_admin` for the product Super Admin staff account
- Added `POST /api/auth/admin-session/` so SuperUser OTP can open Django Admin
- SuperUser login now lands on `/super-admin-dashboard/`; `admin-session/` stays available for Django Admin
- Doctor, helpdesk, and labadmin OTP login and redirects stay unchanged

## 2026-06-27

- Documentation enriched with model/API introspection and business context
