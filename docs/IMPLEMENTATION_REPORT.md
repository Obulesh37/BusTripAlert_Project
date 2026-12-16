# Stage 1–7 Audit Implementation Report

## Scope and outcome

This follow-up audited and corrected confirmed Stage 1–7 implementation issues
while preserving the existing Django/React architecture. The original 15-stage
plan document was not present in the repository. Stage labels below follow the
requested audit scope and do not claim to reconstruct the missing plan. Stage 8
was not started.

Stage 6 reuses the existing `TripSchedule` model. No model or migration changes
were required. Stage 7 customer search/details/stops APIs and pages already
existed and were preserved.

## Changes in this follow-up

- `backend/apps/buses/api_views.py` and `backend/apps/buses/tests.py`: require
  approved-operator status for bus/fleet detail writes; retain admin access and
  test pending-operator denials plus admin access.
- `backend/apps/routes/api_views.py`,
  `backend/apps/routes/serializers.py`, `backend/apps/routes/tests.py`, and
  `backend/apps/routes/tests_geography.py`: enforce public route-stop
  eligibility; correct journey status transitions, completion timing,
  ownership, overlap/cancellation handling, pagination, and operator-less
  route handling; add regressions.
- `backend/apps/routes/tests_customer_search.py`: make the Running Now test
  use the journey's local departure date, so it remains valid across local
  midnight.
- `frontend/src/api/client.js` and `frontend/src/context/AuthContext.jsx`:
  preserve stored JWTs on transient network/server failures; keep clearing
  tokens for invalid/expired refresh responses; add schedule pagination API
  parameters.
- `frontend/src/pages/JourneyManagementPage.jsx` and
  `frontend/src/pages/FleetRoutesPage.jsx`: add pagination, transition-aware
  status choices, correct local datetime conversion, and avoid submitting
  unchanged schedule timestamps during status-only edits.
- `README.md`, `docs/TEAMMATE_SETUP.md`, and this report: document Stage 5–7
  behavior and limitations; setup instructions preserve an existing `.env`.
- `docs/REPOSITORY_AUDIT.md`: provides component statuses, data format and safe
  loading instructions, security findings, and database concurrency limits.

No files were created, no models/migrations were changed, and no production
data was loaded.

## Current follow-up: data, auth, and end-to-end readiness

- Reviewed `backend/data/README.md`, all geography and route JSON files, and
  both geography/route validators and import commands. The geography sources
  have 11 records (1 country, 2 states, 2 districts, 2 cities, 2 localities,
  2 bus stops); towns/villages are empty. There are no route or ordered
  route-stop records. Both stop candidates remain unverified; one source has
  an OSM precision warning. No authoritative timetable or route-stop ordering
  is bundled.
- The geography importer was exercised against a fresh **in-memory SQLite**
  database, not the configured database. It created 11 candidate rows on the
  first run, skipped all 11 unchanged rows on the second, and left both stops
  unverified and not approved for pickup. This verifies import mechanics and
  idempotence only, not source authority or production safety.
- The exact schema, evidence fields, placeholder-only JSON fragments, and
  safe isolated import procedure are in `docs/REPOSITORY_AUDIT.md`. Source
  files must not mark records verified/approved. Admin review and verification
  are required after import.
- `import_route_data` creates routes without an operator owner. Operator
  journeys require a route owned by that same operator as its bus. Therefore,
  operator route drafts must currently be created/owned through `/routes`
  using reviewed geography, or a separately approved ownership-assignment
  workflow must exist.
- JWTs are in browser `localStorage`; refresh rotates and blacklists the old
  token; logout attempts server blacklist and clears local state even if the
  request fails. Transient refresh network/5xx failures preserve stored
  tokens; 400/401 failures clear them. The identified risks are token exposure
  if same-origin JavaScript is compromised, local-only logout when API
  revocation fails, and cross-tab refresh races. No XSS exploit was confirmed.
- Login limits (5 failures per IP/email, 15 per IP per 300 seconds) and DRF
  throttles rely on process-local `LocMemCache`, so limits do not coordinate
  across multiple workers or machines. A shared atomic cache would require an
  infrastructure change; authentication architecture was not changed.
- A real manual flow is documented in the audit report. It has not been
  demonstrated. Admin/operator/bus steps are individually implemented, but
  route eligibility, journey creation, customer search, and journey details
  depend on the missing reviewed geography, eligible operator-owned route,
  and real journey records.

## Verification

Commands were run from the project root unless a working directory is shown.
The verification below includes the final rerun after these report updates:

| Command | Result |
|---|---|
| `Set-Location backend; python manage.py check` | Passed; no system-check issues. |
| `Set-Location backend; python manage.py makemigrations --check --dry-run` | Passed; no changes detected. |
| `Set-Location backend; python manage.py test` | Passed: 146 tests in 849.045 seconds. This includes Stage 6 ownership/journey regressions. |
| `Set-Location backend; python manage.py test apps.routes.tests_customer_search.CustomerJourneySearchTests.test_running_filter_requires_explicit_running_status` | Passed: 1 test. |
| `Set-Location backend; python manage.py test apps.buses.tests.BusAPITests.test_pending_operator_cannot_modify_bus_or_fleet` | Passed: 1 test, including admin write access. |
| `Set-Location backend; python manage.py validate_geography_data` | Passed; validated 11 source records. |
| `Set-Location backend; python manage.py validate_route_data` | Passed as a validator; found 0 route candidates, 0 route-stop records, and 0 candidates meeting the stop-count threshold. |
| Isolated geography import check (`DATABASE_URL=sqlite:///:memory:`; migrate, import twice, count and verify flags) | Passed: first import created 11; repeat skipped 11; no verified or approved-pickup stops. This did not touch the configured database. |
| `Set-Location frontend; npm run build` | Passed; Vite transformed 126 modules and built production assets. |
| `git diff --check` | Passed after both reports were updated. |

The first full Django run found one failure in the Running Now test: the
fixture searched using `timezone.localdate()` even though its in-progress
journey departed one hour earlier, on the previous local date when run just
after midnight. The test now derives its query date from that journey's
departure timestamp. The focused test passed, followed by the passing complete
146-test suite.

Frontend lint/test scripts are not configured in `frontend/package.json`;
production build is the available frontend verification.

## Stage 1–7 status summary

| Stage / requested component | Status | Evidence and remaining work |
|---|---|---|
| Stage 1: foundation | PASS | Project structure, setup, system checks, migrations, and frontend production build are verified. |
| Stage 2: auth/RBAC foundation | PASS | Backend account, permission, and CORS coverage is included in the passing suite. |
| Stage 3: authentication | PARTIAL | JWT/session flows and refresh/logout protections are tested; transient refresh errors no longer erase tokens. JWT `localStorage` exposure and per-process `LocMemCache` rate limits remain risks. |
| Stage 4: buses | FIXED | Pending operators can no longer modify/deactivate buses or fleets; admin writes remain supported. Focused test and full suite passed. |
| Stage 4: operators | PASS | Approval and ownership rules are covered; onboarding still requires real operator records. |
| Stage 4: routes | PARTIAL | Verification and eligibility rules exist, but there are no authoritative route candidates. Public stop lists now hide ineligible routes. |
| Stage 4: stops | PARTIAL | Ordered verified-stop requirements exist, but route-stop source data is empty and the two bus-stop candidates are unverified. |
| Stage 5: bus/fleet operations | PASS | Ownership and approval gates are tested; requires approved operator profiles to operate. |
| Stage 6: journey management | PARTIAL (data-blocked) | `TripSchedule` APIs and journey regressions pass; there are no eligible real routes to schedule. PostgreSQL concurrency behavior remains unverified. |
| Stage 7: customer discovery | PARTIAL (data-blocked) | Search/details/stops and schedule filters are tested; no eligible real journey data exists and GPS tracking is unavailable. |

## Remaining risks and work

- Source and review authoritative geography and route data before real Stage 6/7
  journeys can be created or discovered. The empty route datasets are a data
  readiness blocker, not a reason to synthesize or import demo records.
- Live GPS tracking is not implemented. Running Now relies on explicit
  `IN_PROGRESS` status and current schedule bounds; it does not assert verified
  live bus movement.
- The default SQLite database does not honor `select_for_update`. No
  PostgreSQL concurrency test or production database target was available, so
  schedule-overlap concurrency safety is not verified or claimed.
- `LocMemCache` rate limits do not coordinate across workers. Browser JWTs in
  `localStorage` remain exposed if an XSS vulnerability is introduced.
- No frontend lint or unit-test scripts are configured.
- The full admin-to-customer manual flow has not been run; missing authoritative
  route/stop data blocks it. Do not interpret test-only synthetic route records
  as proof of operational end-to-end readiness.
- No commit or push was made, and no database or migration reset was performed.

## Modified files

- `README.md`
- `backend/apps/buses/api_views.py`
- `backend/apps/buses/tests.py`
- `backend/apps/routes/api_views.py`
- `backend/apps/routes/serializers.py`
- `backend/apps/routes/tests.py`
- `backend/apps/routes/tests_customer_search.py`
- `backend/apps/routes/tests_geography.py`
- `docs/IMPLEMENTATION_REPORT.md`
- `docs/REPOSITORY_AUDIT.md`
- `docs/TEAMMATE_SETUP.md`
- `frontend/src/api/client.js`
- `frontend/src/context/AuthContext.jsx`
- `frontend/src/pages/FleetRoutesPage.jsx`
- `frontend/src/pages/JourneyManagementPage.jsx`
