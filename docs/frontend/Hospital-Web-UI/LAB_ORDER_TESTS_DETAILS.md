# Lab order drawer — Tests details

The Orders drawer section formerly titled **Investigations** is now **Tests**. Each test starts collapsed to the name and urgency. Expanding that test shows its details.

## Card layout

```
ASO Titre                         Routine
Category: Immunology
Selling price: ₹450.00
Home collection: Eligible
TAT: 24h
```

## Rules

- Keep the test name and urgency badge.
- Show category, selling price, home collection, and TAT on the card.
- Missing category, price, or TAT shows `—`.
- Each test expands and collapses on its own. Details stay hidden until that test is opened.

## Files

- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailInvestigationsSection.tsx`
- `Hospital-Web-UI/medixpro/medixpro/components/labs/orders/detail/OrderDetailInvestigationsSection.test.tsx`
- `Hospital-Web-UI/medixpro/medixpro/lib/labs/orders/map-order-row.ts`
