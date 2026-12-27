# Prescription Template Same-Data Validation

## Objective

Prevent a doctor from creating a clinical template with a different name and the same clinical data. Show the validation error in the existing Save Template side toaster.

## Scope

- Backend create validation on `POST /api/consultations/clinical-templates/`
- Same-data check on v1 PATCH when `template_data` can change
- Comparison is per doctor only. Doctors do not share templates
- Keep existing unique-name-per-doctor rule
- Frontend continues to use `toast.error(...)` for API validation errors

## Duplicate definition

Compare only within the requesting doctor's active templates:

- `consultation_type`
- Normalized `template_data`: diagnosis, medicines, investigations, advice, follow_up
- Template name is ignored for this content check

Normalization treats harmless differences as equivalent, including empty diagnosis `meta` versus default provisional meta, UI-only row ids, and item order.

## Out of scope

- Review links or new modal actions
- Mock `/prescriptions/templates` pages
- PDF, WhatsApp, or consultation completion changes
- Deleting or merging existing duplicate records
- Cross-doctor uniqueness

## Tests

- Same content with a different name is rejected
- Same name with different content is still rejected by the existing name rule
- Different dose, duration, or instructions remain allowed
- Different doctors can save the same content
- Existing toaster parser can display the backend message
