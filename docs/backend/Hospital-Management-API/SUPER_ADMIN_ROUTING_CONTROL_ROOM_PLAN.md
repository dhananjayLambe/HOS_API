# Super Admin Lab Assignments and Routing Control Room

## Outcome

`/super-admin-dashboard/assignments/` is a read-only routing control room. Orders still answers what happened to a patient order. This module answers why a lab was selected, which branches were considered, why some were rejected, and where routing failed.

## Count sources

- Routing requests: `RoutingRun`
- Assigned: `RoutingLabOrderAssignment`
- No match and failed: `RoutingRun.routing_status`
- Lab accepted and rejected: `LabOrderAssignment`
- Historical pincode: `RoutingRun.resolved_pincode` plus `resolved_location_source`
- No-match reasons: `RoutingRun.metadata.no_match_summary` and `EligibleLabSnapshot` reject samples

Do not count diagnostic orders for routing KPIs. Do not treat `RoutingLabOrderAssignment.assignment_status` as lab acceptance. Do not treat `ROUTING_COMPLETED` events as assigned.

## APIs

All routes require Super Admin JWT and `routing.view`.

- `GET /api/superadmin/assignments/overview/`
- `GET /api/superadmin/assignments/runs/`
- `GET /api/superadmin/assignments/runs/<id>/`
- `GET /api/superadmin/assignments/pincodes/`
- `GET /api/superadmin/assignments/pincodes/<code>/`
- `GET /api/superadmin/assignments/labs/`
- `GET /api/superadmin/assignments/labs/<id>/`
- `GET /api/superadmin/assignments/exceptions/`

## Out of scope

Orders, lab operations, and the routing engine are unchanged. Automatic reroute, reassignment, eligibility edits, maps, payments, and clinical report download stay out of this module.
