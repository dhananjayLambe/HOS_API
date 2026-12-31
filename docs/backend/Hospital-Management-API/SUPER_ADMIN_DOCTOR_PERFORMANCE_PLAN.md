# Super Admin Doctor Performance

## Outcome

`/super-admin-dashboard/doctor-performance/` is a read-only analytics module. Super Admin observes EMR consultation activity, diagnostic prescription-to-order conversion, lab completion, rupee snapshots, medicine prescribing, and adoption. Doctor, helpdesk, and clinic workflows stay unchanged.

## Count sources

- Completed consultations: `ClinicalEncounter` with status `consultation_completed`, `closed`, or `completed`
- Completion day: `Coalesce(closed_at, consultation_end_time, completed_at, updated_at)` in Django `TIME_ZONE`
- Tests prescribed: `InvestigationItem` with `is_deleted=False`
- Conversion denominator: non-deleted, non-cancelled catalog and package investigation items
- Conversion numerator: denominator rows whose `diagnostic_order_item` points at a non-deleted item on a non-cancelled order
- Orders generated: `DiagnosticOrder` with `source=emr`
- Test lines: `DiagnosticOrderTestLine` on those orders
- Tests completed by labs: `DiagnosticOrderTestLine.status=completed` on EMR orders
- Selling value: non-deleted `DiagnosticOrderItem.price_snapshot` on non-cancelled EMR orders
- Completed selling value: items whose every test line is `completed`, at item grain
- Doctor earning, lab payout, platform earning: matching order-item snapshots, including recorded zeros
- Medicines: `PrescriptionLine` with `deleted_at` null on prescriptions that are `is_active=True` and `status=finalized`
- Active days and last activity: completed encounters, finalized prescriptions, investigations, and EMR orders

Do not count a linked appointment again. Do not treat appointment `in_consultation` as completed. Do not use `InvestigationStatus.ordered`. Do not add package investigation rows to expanded test lines. Do not use order `completed`, investigation `completed`, or `LabOrderTestExecution` for lab completion. Do not use `DiagnosticOrder.final_amount` for selling value. If the conversion denominator is 0, conversion is `null`.

## APIs

All routes require Super Admin JWT and `doctor_performance.view`. GET only.

- `GET /api/superadmin/doctor-performance/overview/`
- `GET /api/superadmin/doctor-performance/trends/`
- `GET /api/superadmin/doctor-performance/doctors/`
- `GET /api/superadmin/doctor-performance/doctors/<id>/`
- `GET /api/superadmin/doctor-performance/filters/`

Payloads include the selected period, count sources, date fields, conversion denominator, metric definitions, and unavailable metrics. Clinical notes, diagnosis, medicine instructions, and report contents stay out.

## Out of scope

Lab Performance, Revenue and Settlements, overview `doctor_orders` / `doctor_delivered_reports`, doctor EMR writers, and clinical drill-down stay unchanged.
