# Stage 6 - Journey Management

**Status: IMPLEMENTED; real operational use is blocked until Stage 4 has
reviewed, eligible route data.**

## Implemented behavior

Journey schedules reuse the existing `TripSchedule` model. Operators can
create, list, update, and manage journeys using their own active bus and an
approved, eligible route they own. Boarding and destination stops must belong
to the route and appear in forward sequence.

The APIs validate future departure times, arrival after departure, bus/route/
operator ownership, active bus status, and schedule conflicts. Status changes
follow the allowed schedule transitions; completion cannot occur before the
scheduled arrival, and completed/cancelled journeys are terminal. Operator
journey lists are paginated.

## Main endpoints and page

- `/api/v1/operator/journeys/` — operator-scoped journey list/create.
- `/api/v1/operator/journeys/{id}/` — operator-scoped journey detail/update.
- Frontend: `/dashboard/operator/journeys` in
  [JourneyManagementPage.jsx](../frontend/src/pages/JourneyManagementPage.jsx).

## Verification and limitation

Backend tests cover invalid/unapproved routes, inactive buses, ownership,
stop sequence, status transitions, schedule conflicts, pagination, and a
complete admin-to-operator workflow using clearly test-only verified fixtures.
The full suite passed 160 tests; one PostgreSQL-only concurrency regression
was skipped because this environment uses SQLite, which does not provide
row-level `select_for_update` locking.

No authoritative eligible route is present in the shared data, so real
operator journeys cannot currently be scheduled. The test fixture proves the
software workflow only; it is not operational route evidence.
