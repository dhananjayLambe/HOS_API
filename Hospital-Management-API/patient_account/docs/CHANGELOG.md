---
owner: patient_account-team
module: patient_account
version: 1.0
last_updated: 2026-06-27
reviewed_by: —
status: draft
---

# Changelog — patient_account


## 2026-12-31

- Self-register now stores `created_by` as the patient user and `onboarding_source=self`
- Doctor create stores `onboarding_source=doctor`. Helpdesk create stores `onboarding_source=clinic`
- Account create no longer falls back to rows without original creator or source
- Later family profile adds do not overwrite original attribution

## 2026-06-27

- Initial documentation scaffold (Documentation First v2)
