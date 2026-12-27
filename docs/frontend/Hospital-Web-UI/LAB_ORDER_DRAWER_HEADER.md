# Lab order drawer — header collection type

The Orders drawer header now shows the collection type with the order number, status, and urgency.

## Header

```
DX2612277CC441D6    Pending    Routine    Home collection
Rachana lambe
```

- `HOME` shows **Home collection**
- Visit orders show **Lab visit**

## Collection / visit

- **Type** moved to the header
- **Branch** is no longer shown in this drawer
- **Preferred slot** stays in Collection / visit

`order.branch` remains on the row for mapping and API hydration.

## Files

- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailHeader.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailCollectionSection.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailHeader.test.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailCollectionSection.test.tsx`
