# Lab order preferred slot

The Collection / visit drawer section shows the preferred date and time window. Lab admin records this during the patient call.

## Behavior

- Pending orders with no saved slot show the add form and no placeholder dash.
- Pending or accepted orders can add, edit, update, or delete the slot.
- Rejected orders with no slot show `-`.
- In-progress, completed, and cancelled orders stay read-only.
- Date choices: Today, Tomorrow, or a date picker. Past dates are blocked.
- Slot choices: `8 AM - 10 AM`, `10 AM - 12 PM`, `12 PM - 2 PM`, `2 PM - 4 PM`, `4 PM - 6 PM`, `Flexible`.
- Add and Update call `PATCH /api/labs/orders/assignments/<id>/booking-slot/`. Delete calls `DELETE` on the same route. Both refresh the drawer row.

## Backend

Pending writes store `DiagnosticOrder.operational_metadata.booking_slot`. Accept copies that preference into home collection or visit appointment fields. See labs ADR-L006.
