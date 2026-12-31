# Super Admin Sample Collection Monitoring

## Outcome

`/super-admin-dashboard/collections/` is a read-only monitoring module. Super Admin observes existing collection, visit, and sample records. Lab Admin continues to operate.

## Count sources

- Home collections: `LabCollectionRequest`
- Lab visits: `LabVisitAppointment`
- Sample tracking: `LabSampleTracking`
- Home date filter: `preferred_date`, or `created_at` when `date_field=created`
- Visit date filter: `appointment_date`

Do not count home-mode diagnostic orders as collections. Unaccepted or rejected orders stay in Orders and Routing.

## Missing data

Show `Not recorded` when barcode, lab receipt, sample rejection, confirmed home slot, phlebotomist, or failure reason is absent. Do not infer sample receipt from `COLLECTED` or `CHECKED_IN`.

## APIs

All routes require Super Admin JWT and `collection.view`. GET only.

- `GET /api/superadmin/collections/overview/`
- `GET /api/superadmin/collections/home/`
- `GET /api/superadmin/collections/home/<id>/`
- `GET /api/superadmin/collections/visits/`
- `GET /api/superadmin/collections/visits/<id>/`
- `GET /api/superadmin/collections/samples/`
- `GET /api/superadmin/collections/labs/`
- `GET /api/superadmin/collections/labs/<id>/`
- `GET /api/superadmin/collections/exceptions/`

Overview queue `collections` counts open home collections plus unfinished visits.

## Out of scope

Lab workflow, models, migrations, Lab Admin screens, barcode or receipt writers, notifications, maps, payments, and clinical report download stay unchanged.
