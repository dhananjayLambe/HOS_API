# Monthly Revenue

Left menu item **Monthly Revenue** is the last lab menu entry and opens `/lab-dashboard/owner/`. The operational Dashboard stays the daily queues.

## Page

The page uses the same lab shell as Pricing & Services: header title, branch description, and Refresh.

- Sticky filter bar with separate month and year selectors, defaulting to the current Asia/Kolkata month and year.
- Branch filter. Primary admin can choose All branches.
- Largest card: **Business generated through BiggCare AI**, the saved selling price of completed billable work. This is not cash collected.
- Supporting cards: lab payout and platform fee on the same items.
- Order counts and booked/completed/cancelled/rejected test counts use the same capsule style as pricing.
- Top tests sit in two section cards.
- Test-wise and order-wise detail use the lab table style and include patient, date, status, business value, lab payout, and platform fee. Rejected and cancelled rows stay visible with zero earnings.
- Loading uses card skeletons. An empty month uses the lab empty state.
- Note: `Patient payment collection data is not currently available.`

See labs ADR-L008.
