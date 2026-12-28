# Lab Order Booking Details – Implementation Plan

Living implementation notes for the incremental lab-order drawer booking work.

## Scope

Update the existing Lab Orders drawer so a lab admin can:

1. Read the patient phone and dial from their own phone.
2. Display, add, or edit booking address using `PatientAddress` plus an order snapshot.
3. Select home collection or lab visit when the tests allow it.
4. Enter preferred and confirmed date/time.
5. Keep existing Accept order and Reject actions.
6. Store booking details on the diagnostic order.
7. Show status history and admin remarks.
8. Block Accept when mandatory booking details are missing.
9. Show payment details and record patient confirmation of the collected amount.

## Payment display

- Collected amount = sum of active line `price_snapshot` values. This is the amount to take from the patient.
- MRP = collected amount + 15% of collected amount.
- Discount amount = MRP − collected amount.
- Amounts are display-only. Lab admin cannot edit price or quote a different amount.
- Stored `DiagnosticOrder.discount_amount` / `final_amount` are not rewritten by this display.

## Persistence

- `booking_info_source`: `not_provided` / `lab_admin` / `whatsapp`
- Booking address and slot remain on `operational_metadata`
- `patient_agreed_to_booking`, `patient_agreed_at`, `patient_agreed_amount`
- Admin remarks on `LabOrderAssignment.internal_notes`

## Out of scope

Telephony, WhatsApp, price editing, multi-lab splitting, and a second confirmation workflow.
