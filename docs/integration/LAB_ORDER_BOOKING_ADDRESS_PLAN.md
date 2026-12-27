# Lab Order Booking Address

## Goal

Lab admins can see, add, and update the patient/booking address from the Orders drawer Patient section. Address is collapsed by default. Home, Work, and Other types are captured, defaulting to Home.

## Data

- Saved addresses stay on `PatientAddress` (`home` / `work` / `other`).
- The order booking copy lives on `DiagnosticOrder.operational_metadata.booking_address`.
- Home Accept copies that booking snapshot into `LabCollectionRequest.address_snapshot`.
- Optional `area` / `landmark` may live only on the booking JSON.

## API

- `GET /api/labs/orders/assignments/<id>/` returns `patient_addresses`, `booking_address`, formatted `patient_address`, and `address_defaults` for city/state/pincode.
- `PATCH /api/labs/orders/assignments/<id>/` and `PATCH /api/labs/orders/assignments/<id>/booking-address/` are pending-only. They can create, select, or update a `PatientAddress` and write the booking snapshot. Omitted type saves `home`.
- `DELETE /api/labs/orders/assignments/<id>/booking-address/<patient_address_id>/` is pending-only. It deletes the saved `PatientAddress` and clears this order’s booking snapshot when it pointed at that address.

## UI

- Name, age/gender, and phone stay visible. Phone remains display-only.
- Address is a collapsed row for pending, home, and visit orders.
- Empty state: **Add address**. Saved/selected state: one-line preview with type.
- Expanded view can pick a saved address, add another, edit the current one, or delete a mistaken saved address after confirmation.
- Add address prefills city, state, pincode, and country. Street stays empty. Admin can edit the prefilled fields before save.

## Out of scope

- Collection type, slots, price, Accept validation
- Telephony / WhatsApp
- New `PatientAddress` columns for area/landmark
- Rewriting already accepted collection snapshots
