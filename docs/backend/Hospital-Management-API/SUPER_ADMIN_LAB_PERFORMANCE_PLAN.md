# Super Admin Lab Performance

## Outcome

`/super-admin-dashboard/lab-performance/` is a read-only dashboard. Super Admin observes stage-wise operational counts from platform order receipt through lab completion, rejection, and WhatsApp report delivery. Business value, lab payable, and platform earnings reuse Monthly Revenue. Lab Admin workflows stay unchanged.

## Commercial source

[`Hospital-Management-API/labs/api/services/lab_owner_metrics.py`](../../../Hospital-Management-API/labs/api/services/lab_owner_metrics.py) is the commercial source of truth. Super Admin builds a cross-lab assignment queryset and calls `evaluate()`. It does not call Lab Admin HTTP APIs and does not invent a second billable-revenue formula.

Locked commercial rules:

- Month and period windows use `LabOrderAssignment.assigned_at` in Asia/Kolkata.
- Assignments: `is_deleted=False`, attributed by `lab_branch`.
- Items: `deleted_at` null.
- Standalone item is billable when `get_active_report_for_line()` is `READY` or `DELIVERED`.
- Package item is billed once when every non-cancelled child line is billable.
- Rejected assignment, cancelled assignment, or cancelled order stays visible with zero earnings.
- Business value = `price_snapshot`. Lab payable = `lab_payout_snapshot`. Platform earnings = `platform_earning_snapshot`.
- Doctor commission sums `doctor_earning_snapshot` on the same billable items. It is not part of Monthly Revenue totals.
- `collected_amount` stays null. Lab settlement paid stays `Not recorded`.
- Do not use `BranchServicePricing.cost_price`, `DiagnosticOrder.final_amount`, or live branch prices.
- Do not assume selling price equals the three-way split. Flag mismatches. Do not rewrite snapshots.

Do not reuse Doctor Performance rupee rules.

## Stage-wise operational counts

Each stage is its own count. Later stages are not collapsed into earlier ones.

- Orders received from the platform: `DiagnosticOrder` rows. Date basis `order.created_at`.
- Awaiting assignment and no match: `DiagnosticOrder.routing_status`.
- Assigned to lab, accepted, rejected, pending acceptance: `LabOrderAssignment`. Date basis `assigned_at`.
- Home collection and lab visit: `LabCollectionRequest.collection_status` and `LabVisitAppointment.status`.
- Test execution: `LabOrderTestExecution.execution_status` and `DiagnosticOrderTestLine.status`, kept separate.
- Reports ready or delivered: active `DiagnosticTestReport.status`.
- WhatsApp report send: `LabReportDeliveryLog` where `delivery_channel=WHATSAPP`.
- Order completed, partial, cancelled: `DiagnosticOrder.status`.

Platform-wide funnel uses all diagnostic orders. Lab and branch comparison uses assigned work only. Unassigned platform orders stay visible in the funnel and exceptions. Stage counts do not change business value.

## APIs

All routes require Super Admin JWT and `lab_performance.view`. GET only.

- `GET /api/superadmin/lab-performance/overview/`
- `GET /api/superadmin/lab-performance/trends/`
- `GET /api/superadmin/lab-performance/labs/`
- `GET /api/superadmin/lab-performance/labs/<id>/`
- `GET /api/superadmin/lab-performance/branches/`
- `GET /api/superadmin/lab-performance/branches/<id>/`
- `GET /api/superadmin/lab-performance/orders/`
- `GET /api/superadmin/lab-performance/financials/`
- `GET /api/superadmin/lab-performance/exceptions/`
- `GET /api/superadmin/lab-performance/filters/`

Payloads include period, date basis, metric definitions, count sources, `collected_amount: null`, and `collected_amount_note`. Report contents, diagnosis, files, and unmasked patient identifiers stay out. Overview `lab_orders` and `lab_turnaround` stay `not_connected`.

## Out of scope

Revenue and Settlements, payment capture, payout processing, refunds, overview performance cards, and any change to Lab Admin Monthly Revenue.
