# Lab Order Payable Amount Details

Payment display and patient confirmation for the existing Lab Orders drawer.

## Rules

- Collected amount is the sum of active `DiagnosticOrderItem.price_snapshot` values.
- MRP is collected amount plus 15%.
- Discount amount is MRP minus collected amount.
- Lab admin quotes and collects only the collected amount.
- Display discount is not written to `DiagnosticOrder.discount_amount`.
- Accept requires `patient_agreed_to_booking` and a matching `patient_agreed_amount`.

## API

- Assignment detail returns `payment` and patient agreement fields.
- `PATCH /api/labs/orders/<assignment_id>/booking/` records pending confirmation.
