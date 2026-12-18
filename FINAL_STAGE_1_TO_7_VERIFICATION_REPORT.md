# Final Stage 1–7 Verification Report

Verification date: 2026-12-18

## Outcome

Stages 1, 2, and 5 meet their software implementation and verification
criteria. Stage 3 and Stage 4 cannot be marked complete because the
authoritative real-world data needed by their requirements is not available.
Stages 6 and 7 are implemented and tested with explicitly test-only fixtures,
but cannot provide real operational journeys until eligible Stage 4 data is
reviewed and approved. No fabricated locations, routes, or GPS coordinates
were added. No Stage 8–15 work was introduced.

| Stage | Name | Implementation and verification | Real-world/data status |
|---|---|---|---|
| 1 | Project Setup and Architecture | **COMPLETED.** Clean local clone installed backend dependencies, passed Django checks and migration drift check, applied migrations to fresh SQLite, and installed/build frontend. | SQLite remains the default; no developer database or secret is needed. |
| 2 | Authentication and Role Management | **COMPLETED.** Full backend suite covers sessions, JWT rotation/revocation, permissions, role gates, operator approval and ownership. | Authenticated browser login/logout was not separately exercised in this task. |
| 3 | Geography Master Database | **BLOCKED.** Models, source provenance, import/validation, admin verification, public filtering, and frontend workflows exist. | Only 11 partial geography candidates are bundled; none of the two bus-stop candidates is verified or an approved pickup. Complete authoritative coverage was unavailable. |
| 4 | Approved Routes, 15+ Stops and GPS | **BLOCKED.** Route authoring, 15-stop/13-intermediate eligibility, GPS provenance, verification/approval, and APIs exist and are tested. | `routes.json` and `route_stops.json` contain no entries; there are no authoritative route schedules or approved eligible routes. |
| 5 | Fleet and Bus Management | **COMPLETED.** Backend ownership, validation, approval gating, and fleet/bus regression tests pass; frontend production build passes. | Fleet and bus records are user/database-managed, not bundled sample data. |
| 6 | Journey Management | **SOFTWARE IMPLEMENTED; OPERATIONAL DATA BLOCKED.** Journey APIs and page are covered by backend tests, including a test-fixture admin-to-operator flow. | No eligible real route is available. PostgreSQL-only overlap concurrency test is skipped on SQLite. |
| 7 | Customer Search and Bus Discovery | **SOFTWARE IMPLEMENTED; OPERATIONAL DATA BLOCKED.** Search/detail/stops APIs and UI are implemented; test fixture verifies the 15-stop search-to-detail flow. | There are no real eligible routes or journeys in the shared dataset. Live GPS is not implemented. |

## Work completed by stage

### Stage 1 — Setup and architecture

- Preserved the existing Django backend, React/Vite frontend, and SQLite local
  default.
- Verified environment examples, pinned backend requirements, npm lockfile,
  static/media configuration, CORS/CSRF settings, and ignore rules.
- Verified fresh-clone dependency installation, fresh database migrations,
  and frontend production build.
- GitHub Actions workflow is configured for Django checks, migration drift,
  backend tests, `npm ci`, and frontend build.

### Stage 2 — Authentication and roles

- Verified email/password and session authentication, passenger/operator/admin
  role gates, operator approval/rejection/suspension, JWT access/refresh
  rotation and blacklist logout, and protected APIs.
- Tests cover invalid/expired/tampered/blacklisted refresh credentials and
  cross-user token isolation.
- Frontend uses protected routes, in-memory access tokens, and HttpOnly
  refresh-cookie transport.

### Stage 3 — Geography master

- Geography hierarchy, duplicate constraints, coordinate validation,
  source/GPS provenance, repeat-safe import commands, admin verification,
  public verified-only APIs, and frontend browsing/management are implemented.
- Validation found 11 source candidates, of which only 2 are bus stops; both
  remain unverified and not approved for pickup.
- This stage remains blocked until complete, reliable source data is supplied
  and administrators review/verify it.

### Stage 4 — Routes, stops, approval, and GPS

- Route creation/management, ordered stops, endpoint and duplicate checks,
  contiguous sequence checks, 15-distinct-stop/13-intermediate threshold,
  source/GPS provenance, admin verification/approval, and public eligibility
  filtering are implemented.
- Route validation found 0 route candidates and 0 route-stop records. The
  required real-world route data is absent, so no route is eligible or
  approved.

### Stage 5 — Fleet and buses

- Operator-owned bus/fleet CRUD, bus registration uniqueness, capacity/status,
  fleet assignment, approved-operator write gates, admin access, and
  cross-operator isolation are implemented and covered by tests.
- Frontend management is included in `FleetRoutesPage.jsx`.

### Stage 6 — Journeys

- `TripSchedule` supports operator-owned schedule creation and management,
  bus/route/stop validation, schedule conflicts, pagination, and status
  transitions.
- An API workflow test exercises admin approval, bus setup, route verification
  using test fixtures, journey creation, and customer discovery.
- SQLite does not provide row-level locking; the PostgreSQL-only concurrency
  test was skipped and is not claimed as verified.

### Stage 7 — Customer discovery

- Public search, detail, and ordered-stop APIs require verified stops,
  approved eligible routes, valid operator/bus ownership, active schedules,
  and valid journey sections.
- Filters include date, optional departure time, bus text, status, and
  pagination. Frontend search/detail pages include loading, empty, and error
  states.
- Test fixtures prove the workflow only; the bundled data contains no real
  searchable journey.

## Files created or modified for this verification

- Modified `README.md` with the requested Stage 1–7 status table and links.
- Added `docs/STAGE_1_PROJECT_SETUP.md`.
- Added `docs/STAGE_2_AUTHENTICATION_AND_ROLES.md`.
- Updated `docs/STAGE_3_GEOGRAPHY.md` and `docs/STAGE_4_ROUTES.md` with
  explicit blocked status.
- Reconciled `docs/IMPLEMENTATION_REPORT.md` and
  `docs/REPOSITORY_AUDIT.md` with this report's stage mapping and latest
  verification.
- Added `docs/STAGE_5_FLEET_AND_BUS_MANAGEMENT.md`.
- Added `docs/STAGE_6_JOURNEY_MANAGEMENT.md`.
- Added `docs/STAGE_7_CUSTOMER_SEARCH.md`.
- Added this final report.

No application code, dependency manifests, database files, or migrations
were changed for this documentation/verification task.

## APIs and frontend pages in scope

- Accounts: `/api/v1/accounts/` registration, login, token, refresh, logout,
  profile, and password endpoints.
- Operators: `/api/v1/operators/` profile registration, approval/rejection,
  and workspace endpoints.
- Buses/fleets: `/api/v1/buses/` and `/api/v1/buses/fleets/`.
- Geography: `/api/v1/geography/` candidate/admin workflows and verified
  public lists/search.
- Routes: `/api/v1/routes/` route, ordered stop, verification, eligibility,
  and approval APIs.
- Operator journeys: `/api/v1/operator/journeys/`.
- Customer journeys: `/api/v1/journeys/search/`,
  `/api/v1/journeys/{id}/`, and `/api/v1/journeys/{id}/stops/`.
- React routes/pages include authentication and role dashboards,
  `GeographyPage`, `GeographyAdminPage`, `RouteMasterPage`,
  `FleetRoutesPage`, `JourneyManagementPage`, `JourneySearchPage`, and
  `JourneyDetailsPage`.

## Verification evidence

### Working repository

| Command | Result |
|---|---|
| `python manage.py check` (from `backend/`) | Passed; no system-check issues. |
| `python manage.py makemigrations --check --dry-run` (from `backend/`) | Passed; no changes detected. |
| `python manage.py test` (from `backend/`) | Passed: 160 tests in 262.600 seconds; 1 PostgreSQL-only concurrency test skipped on SQLite. |
| `npm run build` (from `frontend/`) | Passed; Vite built production assets after transforming 126 modules. |

### Clean local clone

A temporary local clone was made from tracked Git content; it did not reuse the
project's ignored `.venv`, `node_modules`, `.env`, or SQLite database. With
Python 3.14.6, Node.js 24.18.0, and npm 11.16.0:

- `python -m pip install -r requirements.txt` passed.
- `.env.example` was copied to a local `.env`; a temporary environment
  `SECRET_KEY` was used only for the verification process.
- `python manage.py check` and `python manage.py makemigrations --check
  --dry-run` passed.
- `python manage.py migrate --noinput` applied all migrations to a fresh local
  SQLite database.
- `npm ci` installed 97 packages and reported 0 vulnerabilities.
- `npm run build` passed; 126 modules transformed.
- Django and Vite development servers both started from the clone and returned
  HTTP 200. The backend health endpoint reported SQLite connected.

The full test suite was run in the working repository, not a second time in
the clean clone. Authenticated browser sign-in was not run against the clone.

### Data validation and CI

- Bundled geography validation reported 11 candidate source records.
- Bundled route validation reported 0 route candidates, 0 route-stop records,
  and 0 candidates meeting the stop-count threshold.
- GitHub Actions workflow exists at `.github/workflows/ci.yml` and selects
  Python 3.14 and Node.js 24. It was **not run on GitHub** because no commit or
  push was made.
- No migration changes were required.

## Remaining blockers and non-claims

1. Supply authoritative, appropriately licensed geography, stop, and GPS
   sources; then review and verify the imported hierarchy and pickup points.
2. Supply authoritative operator route/timetable evidence and ordered stop
   memberships covering at least 15 distinct verified stops per eligible
   route. Record GPS provenance for every supplied coordinate. Admin review
   and approval remain required.
3. Use reviewed routes to create operational buses/fleets and journeys; until
   then customer search has no real journeys to return.
4. Run the PostgreSQL-only concurrent schedule test against an isolated
   PostgreSQL service before claiming database-level concurrency verification.
5. GitHub Actions status remains unknown until the changes are pushed and the
   remote workflow executes.

No real-world geography, route, schedule, or GPS verification is claimed.
Live vehicle tracking and seat reservation/ticketing are not implemented.
The full manual, authenticated admin-to-customer workflow has not been run
against real operational records.

## Review and publish commands

No commit or push was made. Review this work from the repository root:

```powershell
git status --short
git diff --check
git diff -- README.md docs
```

After review, commit and push only when ready:

```powershell
git add README.md FINAL_STAGE_1_TO_7_VERIFICATION_REPORT.md docs
git commit -m "Document Stage 1-7 verification status"
git push origin main
```
