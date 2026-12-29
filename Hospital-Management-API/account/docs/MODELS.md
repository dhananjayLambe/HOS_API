---
owner: account-team
module: account
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: draft
---

# Models — account

See [shared_docs](../../shared_docs/) for cross-app registries.

<!-- auto-generated:start -->
## Model reference (auto-generated from source)

### `BusinessIDCounter`

- **Source:** `account/models.py`
- **Fields:** `entity_type`, `counter`, `updated_at`

<!-- auto-generated:end -->

## Super Admin flags on `User`

The product Super Admin is the same `account.User` row used by staff OTP:

- `username` = mobile
- `is_active=True`
- `is_staff=True`
- `is_superuser=False`
- groups `superadmin` and `admin`
- all current model permissions

Doctor, labadmin, and helpdesk accounts keep `is_staff=False`.

