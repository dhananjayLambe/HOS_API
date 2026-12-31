# Super Admin Dashboard Foundation Plan

Phase 1 delivers the Next.js Super Admin portal shell. Login stays in `account`. Dashboard APIs live in the new `superadmin` app. Overview uses placeholders only.

## Architecture

- `account`: OTP, JWT, `ensure_super_admin`, and `POST /api/auth/admin-session/` for Django Admin
- `superadmin`: permission catalog, navigation, overview, and module access APIs
- Next.js `/super-admin-dashboard/`: dashboard interface
- Django Admin `/admin/`: backend maintenance

SuperUser OTP stores JWT and opens `/super-admin-dashboard/`. The dashboard loads `GET /api/superadmin/me/`. It does not call `admin-session/`.

## Permission contract

Portal keys use `resource.action`, for example `doctor.view`, `doctor.create`, `doctor.update`, `doctor.approve`, `doctor.verify_kyc`, and `doctor.suspend`.

Phase 1 maps view, create, and update to Django model permissions. Custom actions are reserved until those modules are built.

Protection has three layers:

1. Backend API permission validation
2. Frontend sidebar visibility
3. Frontend route-level access validation

## Phase 1 APIs

- `GET /api/superadmin/me/`
- `GET /api/superadmin/navigation/`
- `GET /api/superadmin/overview/`
- `GET /api/superadmin/modules/<module>/`

Overview placeholders return `value: null` and `status: "not_connected"`.

## Out of scope

Doctor, clinic, and lab approval screens, live KPIs, revenue workflows, and role-specific landing pages.
