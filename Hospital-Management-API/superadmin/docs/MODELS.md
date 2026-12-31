---
owner: superadmin-team
module: superadmin
version: 1.0
last_updated: 2027-01-01
reviewed_by: —
status: draft
---

# Models — superadmin

This app has no models. Super Admin identity stays on `account.User`. Domain records stay in their owning apps.

Collection monitoring reads `LabCollectionRequest`, `LabVisitAppointment`, `LabSampleTracking`, `LabOrderAssignment`, and `LabOrderTestExecution`.

Report monitoring reads `LabOrderTestExecution`, active `DiagnosticTestReport` heads, `DiagnosticReportArtifact` presence, and `LabReportDeliveryLog`.
