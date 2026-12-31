# Doctor Profile Digital Signature Upload

## Outcome

The Profile Settings Digital Signature card uploads a PNG as soon as the doctor selects it. The control stays available when the rest of the KYC card is not in edit mode. After a successful upload, the card shows the filename and a preview.

## UI

- PNG-only and 2 MB checks stay in the signature card.
- A failed upload shows the API error and does not report the rest of the KYC save as successful.
- `/media/` is proxied to Django so signature files can be opened from the profile origin.
- Absolute signature URLs from the API are rewritten to the profile origin before preview and View use them.

## Related backend plan

[DOCTOR_PROFILE_DIGITAL_SIGNATURE_UPLOAD_PLAN.md](../../backend/Hospital-Management-API/DOCTOR_PROFILE_DIGITAL_SIGNATURE_UPLOAD_PLAN.md)
