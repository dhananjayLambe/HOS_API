---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2026-12-30
reviewed_by: —
status: draft
---

# superadmin — AI Context

## Module Purpose

`superadmin` owns Super Admin dashboard APIs, the portal permission catalog, navigation, and the Overview contract. Login stays in `account`.

## Read First

- [docs/BUSINESS_FLOW.md](docs/BUSINESS_FLOW.md)
- [docs/API.md](docs/API.md)
- [docs/PERMISSIONS.md](docs/PERMISSIONS.md)
- [account/AI_CONTEXT.md](../account/AI_CONTEXT.md)

## Main Services

| Path | Role |
|---|---|
| `permissions/catalog.py` | Portal permission keys and Django mapping |
| `navigation.py` | Locked sidebar and permission filtering |
| `overview.py` | Placeholder Overview contract |

## Important Models

This app has no models. It reads `account.User` permissions and domain model permissions owned by other apps.

## Business Rules AI Must Never Violate

- OTP and JWT login stay in `account`
- Backend permission checks are the security boundary
- Overview must not query unverified business statuses
- Unconnected metrics use `value: null` and `status: "not_connected"`
- Doctor overview metrics use locked application and KYC statuses, never `kyc_completed`
- Doctor, helpdesk, and labadmin cannot call Super Admin APIs

## Do Not

- Move staff OTP into `superadmin`
- Treat hidden sidebar items as authorization
- Return fake zeroes for unconnected metrics
