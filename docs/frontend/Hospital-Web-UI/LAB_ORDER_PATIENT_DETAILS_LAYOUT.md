# Lab order drawer — compact Patient and Doctor details

The Orders drawer Patient and Doctor blocks use less vertical space so more of the order stays visible.

## Patient layout

1. Section title: **Patient**
2. One wrapping identity row: patient name, age / gender, mobile number
3. **Address** label and the existing expandable address control

Example:

```
Rachana lambe    31 / Female    9730709922
Address
Add address
```

## Doctor layout

1. Section title: **Doctor**
2. One wrapping row: doctor name, clinic name, clinic number

Example:

```
Dhananjay Lambe    Test Clinic 1    9876501234
```

## Rules

- Name is visually stronger than the other values on the row.
- Patient phone stays display-only. Calling the patient is not available in this release.
- Clinic number is a `tel:` link so lab staff can call the clinic when required.
- Missing age, gender, patient phone, or clinic number shows `—`.
- Identity rows wrap on a narrow drawer instead of overflowing.
- Address add, edit, select, and delete behavior is unchanged.
- Prescription link stays below the Doctor row when present.

## Files

- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailPatientSection.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailDoctorSection.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailPatientSection.test.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailDoctorSection.test.tsx`
