# Stage 1–7 Audit Implementation Report

## Scope and outcome

This follow-up audited and corrected confirmed Stage 1–7 implementation issues
while preserving the existing Django/React architecture. The original 15-stage
plan document was not present in the repository. Stage labels below follow the
requested audit scope and do not claim to reconstruct the missing plan. Stage 8
was not started.

Stage 6 reuses the existing `TripSchedule` model. No model schema or migration
changes were required. Stage 7 customer search/details/stops APIs and pages
already existed and were preserved.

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
  use in-memory access tokens and HttpOnly refresh-cookie transport, preserve
  tokens on transient network/server failures, clear credentials for
  invalid/expired refresh responses, and add schedule pagination API parameters.
- `frontend/src/pages/JourneyManagementPage.jsx` and
  `frontend/src/pages/FleetRoutesPage.jsx`: add pagination, transition-aware
  status choices, correct local datetime conversion, and avoid submitting
  unchanged schedule timestamps during status-only edits.
- `README.md`, `docs/TEAMMATE_SETUP.md`, and this report: document Stage 5–7
  behavior and limitations; setup instructions preserve an existing `.env`.
- `docs/REPOSITORY_AUDIT.md`: provides component statuses, data format and safe
  loading instructions, security findings, and database concurrency limits.
- `backend/apps/accounts/api_views.py` and `backend/apps/demo/tests.py`:
  password login and cookie-mode refresh/logout now ignore stale bearer
  authentication where the cookie/credentials are authoritative; regression
  tests cover expired-bearer login, refresh, and logout plus expired
  refresh-cookie clearing.
- `backend/apps/routes/tests_geography.py`: confirms unassigned imports remain
  unowned and administrator-approved route decisions are not overwritten.
- `backend/apps/routes/tests.py`: adds a PostgreSQL-only concurrent journey
  creation regression using independent request threads and the existing
  schedule API. It is not executable against the configured SQLite database.
- `backend/apps/routes/models.py`, `backend/apps/routes/api_views.py`,
  `backend/apps/routes/customer_api_views.py`, and
  `backend/apps/routes/tests_customer_search.py`: hide operational routes and
  journeys when their operator is suspended or the operator account is
  inactive, while preserving route approval and ownership records. Public
  journey discovery also rejects schedule/route/bus ownership mismatches.

No new files or model schema/migration changes were made, and no production
data was loaded.

## Additional reliability and usability fixes

- `backend/apps/bookings/api_views.py` and
  `backend/apps/bookings/tests.py`: restrict saved journey requests to
  passenger accounts and return the existing request for a repeated identical
  ordered stop pair. A per-user transaction lock serializes competing writes
  on databases that support row locks; concurrent behavior was not tested
  against PostgreSQL. No schema constraint or migration was added.
- `frontend/src/pages/GeographyPage.jsx`: align request visibility with the
  passenger role, block identical pickup/destination choices and already
  saved pairs, and distinguish a successful save from a later list-refresh
  failure.
- `frontend/src/pages/PassengerDashboard.jsx`,
  `frontend/src/pages/AdminDashboard.jsx`, and
  `frontend/src/pages/OperatorDashboard.jsx`: show loading/error states
  instead of premature empty dashboard content; operator profile load errors
  can be retried.
- `frontend/src/pages/JourneySearchPage.jsx` and
  `frontend/src/pages/JourneyManagementPage.jsx`: explain when no verified
  stops exist, disable searches without usable stops, and ignore stale route
  stop responses after the selected route changes.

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
- `import_route_data` leaves routes unowned by default. The
  `--operator-license-number` option assigns a batch only to the explicitly
  selected active, approved operator and rejects conflicting or
  administrator-controlled ownership. Operator journeys still require a
  route owned by the same operator as its bus.
- Public route and journey endpoints now recheck the current operator
  approval status and account activity. Routes remain owned and retain their
  administrator decision when an operator is suspended; they are simply no
  longer exposed as operational service. Customer search also excludes
  schedules whose operator does not own both the route and bus.
- The React client keeps access tokens in module memory and uses an HttpOnly
  refresh cookie; it removes legacy access/refresh `localStorage` keys during
  migration. Cookie refresh rotates and blacklists the old token. Transient
  network/5xx failures do not clear client credentials; invalid/expired
  400/401 responses do. Cookie logout can revoke the refresh token even with
  an expired bearer access token. Logout clears local state even if server
  revocation fails and surfaces that failure. Cross-tab refresh races remain
  possible where Web Locks are unavailable. A live browser smoke test reached
  the frontend and backend health endpoint, rendered the login page, redirected
  unauthenticated admin/operator/passenger dashboards to login, and received
  401 from the protected profile API. No browser test credentials are
  documented or were provided, so login, logout, cookie refresh, and
  authenticated role access were not tested. The unauthenticated page emitted
  two HTTP 400 console responses during auth initialization; no refresh success
  was inferred from them.
- Login limits (5 failures per IP/email, 15 per IP per 300 seconds) and DRF
  throttles use the configured Django cache. Local `DEBUG=True` uses
  process-local `LocMemCache`; `DEBUG=False` requires `REDIS_URL` and selects
  Django's Redis cache rather than silently falling back. This environment has
  no Redis service; a Redis cache write failed explicitly with a connection
  error, and shared-cache rate limiting could not be exercised. Login cache
  threshold reads and failure increments are separate operations, so
  concurrent bursts may exceed the threshold.
- A real manual flow is documented in the audit report. It has not been
  demonstrated. Admin/operator/bus steps are individually implemented, but
  route eligibility, journey creation, customer search, and journey details
  depend on the missing reviewed geography, eligible operator-owned route,
  and real journey records.
- `JourneyRequest` stores a passenger's saved stop selection; it is not a
  booking or seat reservation. No seat inventory decrement/reservation flow
  exists, so booking inventory consistency is not implemented. Schedule
  overlap checks use an atomic transaction and lock the bus row; a
  PostgreSQL-only concurrency test now exists but requires an isolated
  PostgreSQL test service to execute.
- The `tracking` app has placeholder model/view modules and no URL routes.
  Customer APIs explicitly return `live_tracking_available: false`. Live GPS
  needs an authorized device/provider, bus-to-device mapping, a documented
  authenticated telemetry API and timestamped coordinates, plus stale-data
  handling; none is configured here.

## Verification

Commands were run from the project root unless a working directory is shown.
The full suite and system/data checks in this follow-up used Python 3.14
resolved from `PATH`. The test suite used Django's isolated test database; no
configured application database was migrated or modified.

| Command | Result |
|---|---|
| `Set-Location backend; python manage.py check` | Passed; no system-check issues. |
| `Set-Location backend; python manage.py makemigrations --check --dry-run` | Passed; no changes detected. |
| `Set-Location backend; python manage.py test apps.bookings.tests` | Passed: 4 tests in 8.469 seconds, including passenger-only access and duplicate request handling. |
| `Set-Location backend; python manage.py test` | Final rerun: 160 tests in 393.761 seconds; 159 passed, 1 PostgreSQL-only concurrency test skipped on SQLite. |
| Focused auth tests: `apps.demo.tests.JWTAuthAndRefreshTests` | Passed: 13 tests in 26.931 seconds, including cookie login/CSRF, rotation, expired refresh, revocation with an expired bearer token, and bearer compatibility. |
| Final auth/operator-visibility targeted run | Passed: 16 tests in 42.932 seconds, including the auth class, unassigned-route discoverability, and suspended/deactivated operator route and journey visibility. |
| Focused route importer tests | Passed: 4 tests in 10.383 seconds, including explicit approved ownership, pending-operator rejection, unowned routes, and admin decision preservation. |
| Stage 6–7 workflow: `JourneyManagementAPITests.test_operator_to_customer_journey_workflow_with_verified_test_fixtures` | Passed: 1 test in 5.100 seconds; admin approval → operator bus → eligible verified test route → journey → customer search/details/stops. |
| `Set-Location backend; python manage.py validate_geography_data` | Passed; validated 11 source records. |
| `Set-Location backend; python manage.py validate_route_data` | Passed as a validator; found 0 route candidates, 0 route-stop records, and 0 candidates meeting the stop-count threshold. |
| Isolated geography import check (`DATABASE_URL=sqlite:///:memory:`; migrate, import twice, count and verify flags) | Passed in the previous implementation pass: first import created 11; repeat skipped 11; no verified or approved-pickup stops. It did not touch the configured database. |
| `Set-Location frontend; npm run build` | Final rerun passed; Vite transformed 126 modules and built production assets. |
| `Set-Location frontend; npm run` | Only `dev`, `build`, and `preview` scripts are configured; no frontend test or lint command exists. |
| Browser smoke (`localhost:5173` frontend, `localhost:8000` backend) | Health card reported API/database connected and CORS enabled; login rendered; unauthenticated admin/operator/passenger dashboards redirected to login; profile API returned 401. Authenticated flows were blocked by absent test credentials. |
| Browser session initialization | Two HTTP 400 console responses were observed on unauthenticated startup. No refresh success was inferred; test credentials/cookie were unavailable. |
| Current shared browser page | `chrome-error://chromewebdata/`; no live UI smoke test was possible during this follow-up. Prior unauthenticated browser observations remain limited to the earlier audit. |
| Production Redis settings probe (`DEBUG=False`, no `REDIS_URL`) | Expected refusal: Django raised `ImproperlyConfigured`, requiring `REDIS_URL`. |
| Redis cache probe (`redis://127.0.0.1:6379/0`) | Redis backend selected; cache operation failed with connection error because Redis was unavailable. No process-local fallback occurred. Shared-cache rate limiting was not testable. |
| Local PostgreSQL/Redis availability | `127.0.0.1:5432` and `127.0.0.1:6379` were unavailable; Docker CLI and tracked Compose/Docker setup were absent. Django's configured database is SQLite with `DEBUG=True`. PostgreSQL concurrency behavior is unverified. Safe Redis and PostgreSQL test procedures are recorded in `docs/REPOSITORY_AUDIT.md`; neither procedure was run. |
| `git diff --check` | Passed after report edits; no whitespace errors. |

The final full suite ran 160 tests (159 passed, 1 PostgreSQL-only skip) with the
Running Now midnight regression and operator visibility checks included. An
intermediate 121-test focused run exposed one compatibility failure because a provisional
filter hid an eligible unassigned route (119 passed, 1 failed, 1 PostgreSQL
test skipped). The filter was corrected to preserve unassigned route
discoverability; the targeted 16-test follow-up passed. The end-to-end workflow
uses isolated synthetic test fixtures, not real route or stop data.

Frontend lint/test scripts are not configured in `frontend/package.json`;
production build is the available frontend verification.

## Stage 1–7 status summary

| Stage / requested component | Status | Evidence and remaining work |
|---|---|---|
| Stage 1: foundation | PARTIAL | System/migration checks, backend API workflow, production build, and unauthenticated browser health/redirect smoke pass; authenticated frontend/API integration remains untested without credentials. |
| Stage 2: auth/RBAC foundation | PASS | Backend account, permission, CORS, and passenger-only saved-request access coverage is included in the passing suite. |
| Stage 3: authentication | PARTIAL | Cookie/CSRF, bearer compatibility, refresh rotation, revocation, expired tokens, and role gates have backend coverage. Login, cookie refresh, and logout ignore stale bearer tokens as appropriate. Authenticated browser flows lack test credentials; shared Redis rate limiting is not verifiable without Redis. |
| Stage 4: route ownership | PARTIAL | Import assigns owners only when explicitly selected and approved; unassigned routes remain unowned. Assigned routes are no longer public operational data while their operator is suspended/deactivated. No approved operator or authoritative routes were loaded. |
| Stage 4: routes | PARTIAL | Verification and eligibility rules exist, but there are no authoritative route candidates. Public route endpoints hide ineligible or suspended-owner routes; eligible unassigned routes remain discoverable. |
| Stage 4: stops | PARTIAL | Ordered verified-stop requirements exist, but route-stop source data is empty and the two bus-stop candidates are unverified. |
| Stage 5: operators/bus/fleet operations | PARTIAL | Approval/rejection, ownership, and bus/fleet gates are tested. Pending operators cannot modify/deactivate buses or fleets; admin writes remain supported. Real operator and bus records have not been loaded or validated. |
| Stage 6: journey management | PARTIAL (data/infrastructure-blocked) | Schedule APIs and synthetic workflow pass; no eligible operational route data exists, PostgreSQL concurrency was not run, and booking/seat inventory is not implemented. |
| Stage 7: customer discovery | PARTIAL (data/infrastructure-blocked) | Search/details/stops and loading/empty/error UI states are implemented and covered at API/build level; saved passenger selections are role-restricted and duplicate pairs are idempotent. No eligible real journeys or live GPS provider exist. Journey-search/detail UI was not browser-tested; the current shared browser page is unavailable. |

## Remaining risks and work

- Source and review authoritative geography and route data before real Stage 6/7
  journeys can be created or discovered. The empty route datasets are a data
  readiness blocker, not a reason to synthesize or import demo records. Supply
  official route/stop evidence in the JSON schema documented by the audit, and
  licensed service dates, departure/arrival times, fare, bus/operator and
  boarding/destination stop mappings for the approved operator to enter.
- Live GPS tracking is not implemented; the `tracking` app is a placeholder
  and there is no provider/device integration. Running Now relies on explicit
  `IN_PROGRESS` status and current schedule bounds; it does not assert verified
  live bus movement. A provider and authenticated telemetry interface are
  required.
- The default SQLite database does not honor `select_for_update`. A
  PostgreSQL-only concurrent journey test now exists but is skipped on SQLite;
  no PostgreSQL service was available to execute it, so concurrency safety is
  not verified or claimed.
- Seat inventory and booking are not implemented. `JourneyRequest` is a saved
  customer selection, not a seat reservation.
- Local development uses `LocMemCache`, which does not coordinate across
  workers. Production configuration requires Redis, but no Redis server/URL
  was available and no Docker/Compose Redis setup exists; distributed rate
  limiting is not demonstrated. The browser client uses memory-only access
  tokens and an HttpOnly refresh cookie. Only unauthenticated browser smoke
  checks were possible; no test account credentials were available for login,
  logout, refresh, or authenticated role testing.
- Redis failure is fail-closed in the tested configuration: with `DEBUG=False`
  and no `REDIS_URL`, Django settings raise `ImproperlyConfigured`; with a
  Redis URL pointing to the unavailable local service, the Redis cache backend
  raised a connection error without switching to local memory.
- No frontend lint or unit-test scripts are configured.
- The full admin-to-customer manual flow has not been run; missing authoritative
  route/stop data blocks it. Do not interpret test-only synthetic route records
  as proof of operational end-to-end readiness.
- No commit or push was made, and no database or migration reset was performed.

## Modified files

- `backend/apps/accounts/api_views.py`
- `backend/apps/bookings/api_views.py`
- `backend/apps/bookings/tests.py`
- `backend/apps/demo/tests.py`
- `backend/apps/routes/api_views.py`
- `backend/apps/routes/customer_api_views.py`
- `backend/apps/routes/models.py`
- `backend/apps/routes/tests.py`
- `backend/apps/routes/tests_customer_search.py`
- `backend/apps/routes/tests_geography.py`
- `docs/IMPLEMENTATION_REPORT.md`
- `docs/REPOSITORY_AUDIT.md`
- `docs/STAGE_3_GEOGRAPHY.md`
- `frontend/src/pages/AdminDashboard.jsx`
- `frontend/src/pages/GeographyPage.jsx`
- `frontend/src/pages/JourneyManagementPage.jsx`
- `frontend/src/pages/JourneySearchPage.jsx`
- `frontend/src/pages/OperatorDashboard.jsx`
- `frontend/src/pages/PassengerDashboard.jsx`
