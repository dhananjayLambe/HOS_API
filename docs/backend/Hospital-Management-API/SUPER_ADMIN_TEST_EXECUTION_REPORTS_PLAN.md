# Super Admin Test Execution and Reports Monitoring

## Outcome

`/super-admin-dashboard/reports/` is a read-only monitoring module. Super Admin observes existing execution, report, artifact, and delivery records. Lab Admin continues to upload, correct, and deliver.

## Count sources

- Test executions: `LabOrderTestExecution` with `is_deleted=False`
- Active reports: `active_reports_queryset()`
- Report lifecycle and `delivery_status` stay on the active report row
- Delivery logs: `LabReportDeliveryLog`
- Date filters use `created_at` in Django `TIME_ZONE`

Do not count diagnostic test lines or diagnostic orders as executions. Do not use legacy `DiagnosticReport`.

## Missing data

Show `Not recorded` when execution timestamps, `ready_at`, `delivered_at`, primary artifact, or failure reason is absent. Do not infer execution progress from report status, or delivery from report `delivered`.

## APIs

All routes require Super Admin JWT and `report.view`. GET only.

- `GET /api/superadmin/reports/overview/`
- `GET /api/superadmin/reports/executions/`
- `GET /api/superadmin/reports/executions/<id>/`
- `GET /api/superadmin/reports/`
- `GET /api/superadmin/reports/<id>/`
- `GET /api/superadmin/reports/deliveries/`
- `GET /api/superadmin/reports/exceptions/`

Overview queue `reports` counts active reports that are not lifecycle-delivered, plus failed deliveries.

## Out of scope

Lab workflow, report upload, correction, delivery, retry, download, models, migrations, Lab Admin screens, Orders tracking, Sample Collection, and the separate Report Delivery placeholder stay unchanged.
