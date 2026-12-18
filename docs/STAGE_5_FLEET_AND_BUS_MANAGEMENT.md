# Stage 5 - Fleet and Bus Management

**Status: COMPLETED for the implemented workflows and automated verification.**
Production fleet records are local database data and are not included in the
repository.

## Implemented behavior

- Operators can create, view, update, activate/deactivate, and manage their own
  buses and fleets.
- Bus records include unique registration numbers, type, seat capacity,
  optional layout and amenities, status, and operator ownership.
- Fleets have operator-scoped names and can be assigned only buses belonging
  to the same operator. Inactive buses and invalid route assignments are
  rejected by API validation.
- Operational writes require an approved operator profile. Administrators
  retain authorized management access.
- API queries enforce operator ownership; one operator cannot read or modify
  another operator's buses or fleets.

## Main endpoints and page

- `GET/POST /api/v1/buses/`
- `GET/PATCH/DELETE /api/v1/buses/{id}/`
- `GET/POST /api/v1/buses/fleets/`
- `GET/PATCH/DELETE /api/v1/buses/fleets/{id}/`
- `/api/v1/buses/fleets/{id}/buses/` for fleet assignments.
- Frontend operator/admin workspace: `/fleet-routes` in
  [FleetRoutesPage.jsx](../frontend/src/pages/FleetRoutesPage.jsx).

## Verification

The full backend suite passed and includes bus ownership isolation, duplicate
registration rejection, capacity/status validation, route assignment checks,
cross-operator fleet assignment checks, inactive-bus handling, and pending
operator write denial. The React production build passed. No authenticated
browser CRUD session or live production records were available for verification.
