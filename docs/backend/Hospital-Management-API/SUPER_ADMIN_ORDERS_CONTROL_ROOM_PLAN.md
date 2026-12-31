# Super Admin Orders Control Room

Turn the Super Admin Orders placeholder into a read-only diagnostic operations control room. Mobile lookup sits at the top of the page so support can identify the patient, list every order, and open tracking without leaving the Orders module.

## Locked decisions

- Read-only monitoring. No status edits, reassignment, report upload, clinical report download, or payment settlement.
- Super Admin sees the full patient mobile number.
- Lookup is Super Admin only. Helpdesk stays blocked by `IsSuperAdminUser`.
- Gate APIs with `IsAuthenticated`, `IsSuperAdminUser`, and existing `diagnostic_order.view`.
- Keep order, routing, lab acceptance, execution, and report delivery as separate fields.
- Timeline uses real timestamps only. Overdue uses configured TAT.
- Connect overview `diagnostic_orders` to `DiagnosticOrder` count and `orders_awaiting_lab` to assignments still `PENDING`.

## APIs

- `GET /api/superadmin/orders/overview/`
- `GET /api/superadmin/orders/`
- `GET /api/superadmin/orders/lookup/`
- `GET /api/superadmin/orders/pending-actions/`
- `GET /api/superadmin/orders/labs/`
- `GET /api/superadmin/orders/labs/<id>/`
- `GET /api/superadmin/orders/<id>/`

## Support workflow

Enter mobile, identify the patient, view all orders, select one order, read current status. If multiple accounts match, require selection and do not merge. Family profiles stay labelled on the same account.
