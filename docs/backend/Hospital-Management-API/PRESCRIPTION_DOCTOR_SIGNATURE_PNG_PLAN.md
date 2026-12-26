# Doctor Signature PNG on Prescriptions

## Objective

Allow doctors to upload a handwritten signature as a PNG through the existing Profile Settings Digital Signature field, then show that image on generated prescription PDFs.

## Scope

- Reuse `KYCStatus.digital_signature` and the existing Profile Settings upload. Do not add another upload field, model, or migration.
- Accept PNG only. Maximum file size 2 MB. Validate actual image content, not only filename or MIME type.
- Store new files as `doctor_signatures/{doctor_uuid}/{doctor_uuid}_{uuid}.png`, matching the doctor photo media layout.
- Retrieve the file through Django storage so local media and later S3 both work.
- Show the signature above the doctor name in the existing bottom-right signature block. Keep the underscore placeholder when no usable PNG is stored.
- Leave PDF generation and WhatsApp delivery flow unchanged.

## Out of scope

- Signature drawing pad
- Automatic background removal
- JPEG or SVG support
- New signature-upload UI
- Cryptographic digital signatures
- Prescription redesign
