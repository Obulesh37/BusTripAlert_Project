# Stage 7 - Customer Search and Bus Discovery

**Status: IMPLEMENTED; real search results are blocked until reviewed route
and journey data is available.**

## Implemented behavior

Public search filters for verified source/destination bus stops, approved
eligible routes, ordered source-before-destination stops, schedule section,
travel date, departure time, bus name/registration, and journey status.
Results are paginated and ordered by departure time. Public details and
ordered stops hide invalid, cancelled, inactive, unapproved, or
cross-operator journeys.

The React pages provide loading, empty, and error states, search filters, and
journey detail/ordered-stop views. The API explicitly reports that live GPS
tracking is unavailable; an operator-entered `IN_PROGRESS` status is not a
live location signal.

## Main endpoints and pages

- `GET /api/v1/journeys/search/`
- `GET /api/v1/journeys/{id}/`
- `GET /api/v1/journeys/{id}/stops/`
- Frontend search: `/journeys` in
  [JourneySearchPage.jsx](../frontend/src/pages/JourneySearchPage.jsx).
- Frontend detail: `/journeys/{id}` in
  [JourneyDetailsPage.jsx](../frontend/src/pages/JourneyDetailsPage.jsx).

## Verification and limitation

The backend tests cover date/time/status/bus filters, section ordering,
invalid and unapproved source records, pagination, and public detail/stops.
The test-only Stage 6–7 workflow creates an eligible 15-stop fixture and
confirms journey creation, customer search, detail, and ordered stops. The
full suite passed 160 tests; the frontend production build passed.

The tracked source data has zero routes and zero route stops and no verified
bus stops. Therefore there are no real eligible journeys to discover, and
this implementation must not be described as having verified real-world
service coverage.
