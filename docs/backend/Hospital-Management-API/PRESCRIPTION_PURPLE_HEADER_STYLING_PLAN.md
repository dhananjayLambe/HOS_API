# Prescription Purple Header Styling Plan

## Objective

Apply subtle BiggCare AI purple branding to the existing prescription header without redesigning the template.

## Scope

- Template CSS: `Hospital-Management-API/consultations_core/templates/prescriptions/prescription.html`

## Header styling

- Clinic name: `#512080`, bold, keep current 20px size
- Doctor name: `#512080`, bold, keep current 15px size
- Doctor qualification, registration, and mobile: dark text, left-aligned, 11px
- Header background: `#F8F5FC`
- Header divider: thin `1px solid #D8C6EA`
- Keep the existing clinic-left and doctor-right arrangement
- No gradient or saturated background

## Out of scope

- Patient details, diagnosis, medicines, tests, advice
- Footer logo and signature placement
- PDF generation and WhatsApp delivery
- Database migrations
- `prescription_hard_coded.html`
