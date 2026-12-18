# Stage 4 - Routes and Approved Schedules

Stage 4 manages draft, pending, approved, and rejected routes.

**Status: BLOCKED for real-world route approval.** Route authoring, validation,
15-stop eligibility, GPS provenance, admin verification/approval, APIs, and
test-fixture coverage are implemented. The tracked route datasets contain no
routes or ordered stops, and no authoritative route timetable was available.
No actual route is eligible or approved.

## Eligibility

A route can be approved only when it has:

- A distinct origin and destination.
- At least 15 distinct route stops.
- At least 13 intermediate stops.
- Contiguous sequence numbers starting at 1.
- Verified geography master stops and parent hierarchy.
- Verification evidence and a named source for the route and each stop.
- Valid GPS provenance for every supplied coordinate.
- Administrator verification and approval.

Supplied GeoJSON geometry must be independently sourced and is never inferred from straight-line connections.

## Local data

Place sourced route JSON in `backend/data/routes/`:

- `routes.json`
- `route_stops.json`

Both tracked route files currently contain **0 records**. No independently
sourced APSRTC/TSRTC route timetable or ordered bus-stop dataset was available
to include. Consequently there are 0 route candidates, 0 candidates meeting
the 15-stop threshold, 0 eligible routes, and 0 approved routes. The synthetic
GTFS fixtures and generated development route examples are not genuine route
master data and must not be used to claim route coverage.

The geography sample contains two unverified OSM stop candidates in Hyderabad,
which is not enough to construct a valid 15-stop route. Do not infer bus
services or route stop order from city names, straight-line geography, or
nearby stop coordinates. Add a route only when a reliable operator/agency
source provides the service identity and ordered stops; record source,
license, access date, and per-stop evidence. GPS and route geometry must have
their own provenance.

## Commands

```powershell
Set-Location backend
python manage.py validate_route_data
python manage.py import_route_data
```

`validate_route_data` is read-only. It checks source evidence, stable route
IDs, geography stop references, sequence continuity, duplicates, coordinates,
and endpoint/city consistency. It reports incomplete candidates instead of
inventing stops. The importer runs transactionally, stores candidates as
pending/unverified, reports created/updated/skipped/failed counts, and never
sets verification or approval. Administrator-controlled database decisions
are preserved on re-import.

## APIs

- `GET /api/v1/routes/`
- `GET /api/v1/routes/search/?q=<query>`
- `POST /api/v1/routes/<id>/submit/`
- `POST /api/v1/routes/<id>/approve/`
- `POST /api/v1/routes/<id>/reject/`
- `POST /api/v1/routes/<id>/verify/`
- `GET /api/v1/routes/<id>/eligibility/`
- `GET /api/v1/routes/<id>/map/`
- `GET/POST /api/v1/routes/<id>/stops/`
- `POST /api/v1/routes/<id>/stops/reorder/`
- `POST /api/v1/routes/<route_id>/stops/<stop_id>/verify/`

Public APIs expose only active, approved, eligible routes. Administrative approval and rejection require the administrator role.
