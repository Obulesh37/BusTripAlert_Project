# Repository Audit: Stages 1–7

Audit follow-up: 2026-12-17

The original 15-stage plan is not in the repository. Existing test comments and
documentation use different stage labels than this request. The component
results below therefore use the labels explicitly requested here; they do not
claim to reconstruct the missing plan. Stage 8 was not started.

## Stage and component results

| Stage / component | Status | Evidence | Fixes in this audit | Remaining blockers |
|---|---|---|---|---|
| Stage 1: project foundation | PARTIAL | Django checks, migration-drift checks, backend API workflow, React production build, and unauthenticated browser health/redirect smoke pass. | Setup copy commands preserve an existing `.env`. | Authenticated frontend/API integration is unverified without test credentials; GitHub Actions was not run. |
| Stage 2: existing auth/RBAC foundation | PASS | Account, JWT, permission, CORS, and passenger-only saved-request access tests are included in the backend suite. | Journey-request read/write endpoints now require a passenger role. | Official stage mapping cannot be confirmed without the plan. |
| Stage 3: authentication (requested scope) | PARTIAL | Email/password, sessions, JWT access/refresh, rotation, blacklist logout, inactive-user checks, cookie/CSRF tests, and login throttling tests exist. | New frontend uses memory-only access tokens, HttpOnly rotating refresh cookie transport, CSRF token headers, and preserves credentials on transient refresh errors. Password login ignores stale bearer authentication; cookie refresh/logout do likewise, so expired access tokens cannot block cookie operations. Redis is required when `DEBUG=False`. | Legacy API callers can still use JSON refresh tokens; no Redis service or production URL was available. Only unauthenticated browser smoke was possible; no test credentials were documented or provided for login/logout/refresh/role verification. Rate-limit checks can exceed thresholds during concurrent bursts. No frontend test runner is configured. |
| Stage 4: route ownership | PARTIAL | Importer ownership is opt-in and limited to an approved operator; unassigned routes remain unowned and admin decisions are preserved. | Public operational routes are hidden when an assigned operator is suspended/deactivated; unassigned eligible routes remain discoverable. | No real approved operator or authoritative operational route data was loaded. |
| Stage 4: routes | PARTIAL | Route verification/approval requires evidence and eligibility; public route APIs filter for eligible routes and current assigned-operator status. | `import_route_data --operator-license-number` explicitly assigns a batch to an active, approved operator and rejects conflicting, admin-decided, or journey-used ownership. | `routes.json` and `route_stops.json` are empty; authoritative operational route evidence is absent. |
| Stage 4: stops | PARTIAL | Geography hierarchy, source verification, ordered route stops, GPS evidence, and the 15-stop rule have tests. | Operator-less route access no longer raises an attribute error. | `route_stops.json` is empty; only two unverified shared bus-stop candidates exist. |
| Stage 5: operators/buses/fleets | PARTIAL | Operator registration, admin approval/rejection, owner isolation, fleet CRUD, bus assignment, invalid bus handling, and inactive-bus rules are tested. | Bus/fleet detail writes require approved operators while preserving admin access. | Operational use requires administrator-reviewed operator and bus records; no operational records were loaded or validated in this audit. |
| Stage 6: journeys | PARTIAL (data/infrastructure-blocked) | Uses `TripSchedule`; APIs validate owner, eligible route, route-section stops, schedules, statuses, and conflicts. A full endpoint workflow test passes with test-only fixtures. | Corrected status transitions, completion timing, ownership, conflict handling, pagination, and local datetime edits. A PostgreSQL-only concurrency regression now exists. | No eligible approved route data. The PostgreSQL test is skipped on SQLite; seat booking/inventory is not implemented (`JourneyRequest` is a saved selection, not a reservation). |
| Stage 7: customer discovery | PARTIAL (data/infrastructure-blocked) | Search/details/stops filter eligible schedules, ordered sections, dates, status, bus identifiers, and pagination. UI loading, empty, success, and error states exist; fixture workflow reaches search/details/stops. Saved passenger selections are role-restricted and identical repeated pairs are idempotent. | Route-stop endpoint eligibility is consistent with public route detail/search; no-stop, dashboard-loading, and stale route-stop response states are clearer. | No real eligible journey data. Tracking app is a placeholder; live GPS provider/device is not connected. Journey-search/detail UI was not browser-tested; the current shared browser page returned `chrome-error://chromewebdata/`. |

## Real journey data readiness

The validators read the shared source files, not production database rows.
Current checked-in coverage is:

- `backend/data/routes/routes.json` is an empty JSON list (`[]`).
- `backend/data/routes/route_stops.json` is an empty JSON list (`[]`).
- Geography files contain 11 records total: 1 country, 2 states, 2 districts,
  2 cities, 0 towns, 0 villages, 2 localities, and 2 bus-stop candidates.
  Both bus stops are unverified, and one source record includes an OSM
  `fixme=precise tag`; neither stop is an approved pickup point.
- `validate_route_data` therefore reports zero route records, zero route-stop records, and zero candidates meeting its **stop-count threshold**. This count is not full runtime eligibility: routes additionally require admin-verified source evidence, verified geography, correct endpoints, and GPS evidence for any supplied coordinates.
- `sample_gtfs/` and geography CSV/seed commands are expressly demonstration
  data. They are not acceptable authoritative bus-stop or route sources.
- No production data was inspected or modified. `validate_geography_data` and
  `validate_route_data` are file-only validation commands.

An isolated import check ran the bundled geography files against a fresh,
in-memory SQLite database (not the configured database): first import created
11 rows (1 country, 2 states, 2 districts, 2 cities, 2 localities, 2 stops);
the second import created 0 and skipped 11 unchanged rows. Both stops remained
unverified and not approved pickups. This demonstrates that the bundled
candidates pass the importer transaction and repeat-import path. It does not
make them authoritative, suitable for operations, or safe to import to
production without administrator review.

### Required source-file format

All files are UTF-8 JSON arrays. The validators enforce the following schema:

- Every geography row requires globally unique, stable string `id`, nonempty
  `name`, `provenance` (valid HTTP(S) URL), `provenance_name`,
  `verification_notes`, ISO `source_accessed` (`YYYY-MM-DD`),
  `source_license`, and exactly `verification_status: "UNVERIFIED"`.
  `is_verified`, if present, must be false.
- Parent references use stable source IDs: `country_id` for states,
  `state_id` for districts, `district_id` for cities/towns/villages, and
  `city_id` for localities and bus stops. A bus stop's optional `locality_id`
  must refer to a locality in that same city.
- `countries.json`, `states.json`, and `bus_stops.json` require stable `code`.
  City, town, and village `kind` values must match their file (`CITY`, `TOWN`,
  `VILLAGE`). Locality `kind` is one of `LOCALITY`, `AREA`, `COLONY`, or
  `NEIGHBORHOOD`.
- Latitude and longitude must be supplied together, be finite and in range.
  If coordinates are supplied, `gps_provenance` must be a valid HTTP(S) URL
  and `gps_source_name` must be nonempty. `source_type` is optional.
- Country/state codes and stop codes within a city, plus the validator's
  parent/name identities for other geography types, must not duplicate.

Each `routes.json` row requires stable `unique_identifier`, `name`, distinct
`origin` and `destination`, and all five source evidence fields above. Optional
`distance_km` and `estimated_duration_minutes` are descriptive. Optional
`geometry` must be a GeoJSON `LineString` with at least two valid
longitude/latitude pairs and requires `geometry_provenance` (HTTP(S)) and
`geometry_source_name`. A route file must not set `approval_status` to
`APPROVED` or set `verified_by`.

Each `route_stops.json` row requires `route_unique_identifier` referencing a
route in `routes.json`, positive integer `sequence`, and
`geography_stop_code` matching a `code` in `geography/bus_stops.json`, plus
the five route-source evidence fields. Optional `is_verified` must be false
and `verification_status` must be `UNVERIFIED`; optional coordinate pairs
require separate GPS provenance and source name. Stop codes must be distinct
per route and sequence values contiguous from 1. First/last stop cities are
checked against route origin/destination when the referenced city rows exist.
The validator allows incomplete route candidates to be imported as pending;
the application will not make them eligible.

Schema-shaped example fragments are below. **Every value beginning
`REPLACE_WITH_` and every `source.example` URL is a placeholder, not a real
source or location; replace them only with independently verified, licensed
authoritative data. These fragments are not import-ready and do not describe
real geography.**

`geography/countries.json`:

```json
[
  {
    "id": "REPLACE_WITH_STABLE_COUNTRY_ID",
    "name": "REPLACE_WITH_SOURCED_COUNTRY_NAME",
    "code": "REPLACE_WITH_COUNTRY_CODE",
    "provenance": "https://source.example/REPLACE_WITH_COUNTRY_SOURCE",
    "provenance_name": "REPLACE_WITH_SOURCE_TITLE",
    "verification_notes": "REPLACE_WITH_EVIDENCE_AND_REVIEW_NOTES",
    "source_accessed": "YYYY-MM-DD",
    "source_license": "REPLACE_WITH_LICENSE_AND_ATTRIBUTION",
    "verification_status": "UNVERIFIED"
  }
]
```

`geography/bus_stops.json` (a real file set also needs all applicable parent
files and their referenced records):

```json
[
  {
    "id": "REPLACE_WITH_STABLE_STOP_ID",
    "name": "REPLACE_WITH_SOURCED_STOP_NAME",
    "code": "REPLACE_WITH_STABLE_STOP_CODE",
    "city_id": "REPLACE_WITH_CITY_ID",
    "locality_id": "REPLACE_WITH_LOCALITY_ID_OR_OMIT",
    "latitude": 0.0,
    "longitude": 0.0,
    "provenance": "https://source.example/REPLACE_WITH_STOP_SOURCE",
    "provenance_name": "REPLACE_WITH_STOP_SOURCE_TITLE",
    "verification_notes": "REPLACE_WITH_EVIDENCE_AND_REVIEW_NOTES",
    "source_accessed": "YYYY-MM-DD",
    "source_license": "REPLACE_WITH_LICENSE_AND_ATTRIBUTION",
    "gps_provenance": "https://source.example/REPLACE_WITH_COORDINATE_SOURCE",
    "gps_source_name": "REPLACE_WITH_COORDINATE_SOURCE_TITLE",
    "verification_status": "UNVERIFIED"
  }
]
```

For records without sourced coordinates, omit both coordinate fields and both
GPS evidence fields. `0.0` in the sample is a schema placeholder only and must
not be treated as a location.

`routes/routes.json` and one `routes/route_stops.json` row:

```json
[
  {
    "unique_identifier": "REPLACE_WITH_STABLE_ROUTE_ID",
    "name": "REPLACE_WITH_SOURCED_ROUTE_NAME",
    "origin": "REPLACE_WITH_ORIGIN_CITY_NAME",
    "destination": "REPLACE_WITH_DESTINATION_CITY_NAME",
    "provenance": "https://source.example/REPLACE_WITH_OPERATOR_TIMETABLE",
    "provenance_name": "REPLACE_WITH_AUTHORITATIVE_TIMETABLE_TITLE",
    "verification_notes": "REPLACE_WITH_EVIDENCE_AND_REVIEW_NOTES",
    "source_accessed": "YYYY-MM-DD",
    "source_license": "REPLACE_WITH_LICENSE_AND_ATTRIBUTION"
  }
]
```

```json
[
  {
    "route_unique_identifier": "REPLACE_WITH_STABLE_ROUTE_ID",
    "sequence": 1,
    "geography_stop_code": "REPLACE_WITH_EXISTING_STOP_CODE",
    "provenance": "https://source.example/REPLACE_WITH_STOP_ORDER_EVIDENCE",
    "provenance_name": "REPLACE_WITH_ORDER_SOURCE_TITLE",
    "verification_notes": "REPLACE_WITH_EVIDENCE_AND_REVIEW_NOTES",
    "source_accessed": "YYYY-MM-DD",
    "source_license": "REPLACE_WITH_LICENSE_AND_ATTRIBUTION"
  }
]
```

The route-stop example is one row only; a candidate route must have at least
15 distinct ordered stops (13 or more intermediate stops) to meet the
stop-count threshold.

For runtime eligibility, each route needs at least 15 distinct ordered stops
(13 or more intermediate stops), matching first/last stops and selected
geography endpoints, verified geography ancestry, admin verification for the
route and each route stop, and GPS verification/provenance for every supplied
route-stop coordinate.

There is no static timetable/schedule importer. The route JSON imports only
unapproved route and ordered-stop candidates; after review and route approval,
an approved operator creates schedules through the application with an owned
active bus, route, boarding/destination stops, service date, departure/arrival
times, and fare. Before that workflow can use real operations, the operator or
authorized data provider must supply licensed, dated timetable evidence and
stop mappings. If the provider supplies GTFS, its route/trip/stop-time/calendar
records must be reconciled to the JSON route and geography-stop codes; the
bundled `sample_gtfs/` files are synthetic and must not be used.

### Safe loading workflow

Use official/authoritative, licensed geography and route timetable/stop-order
evidence. Confirm attribution and redistribution terms before putting the
source files in the repository. Do not use `sample_gtfs/` or demo CSV/seed data
as operational data. Never copy a production database or point an import at
production merely to test it.

1. Prepare all geography files and the route files from independent source
   evidence. Reconcile parent IDs and stable stop codes. Ensure each route's
   verified candidate has 15 distinct ordered stops, contiguous sequences,
   at least 13 intermediates, and matching endpoint cities. Do not mark
   imported candidates verified or approved in JSON.
2. Select an isolated local/staging database explicitly. For SQLite, set
   `DATABASE_URL` to a new dedicated file path, or use the isolated
   in-memory pattern for a one-process verification. For staging PostgreSQL,
   use its dedicated staging credentials through the normal secret manager;
   never print the URL because it can contain a password. Do not edit or
   overwrite `.env`.
3. Before any import, inspect the resolved Django database **engine and
   database name only**, and stop if it is not the intended disposable/local
   or approved staging database. Run `migrate` only on that isolated target.
4. Validate the geography source directory and route directory before writes:

```powershell
Set-Location backend
python manage.py validate_geography_data C:\path\to\reviewed\geography
python manage.py validate_route_data C:\path\to\reviewed\routes `
  --geography-path C:\path\to\reviewed\geography
```

5. After review and a staging backup/change approval, import geography first,
   then routes. The imports are atomic and repeat-safe, but they still write
   to whichever database Django has selected:

```powershell
python manage.py import_geography_data C:\path\to\reviewed\geography
python manage.py import_route_data C:\path\to\reviewed\routes `
  --geography-path C:\path\to\reviewed\geography
```

For a route file whose every route is genuinely operated by the same already
approved operator profile, route ownership can be assigned explicitly during
the import:

```powershell
python manage.py import_route_data C:\path\to\reviewed\routes `
   --geography-path C:\path\to\reviewed\geography `
   --operator-license-number REPLACE_WITH_APPROVED_OPERATOR_LICENSE
```

Replace the placeholder with the exact operator license number. Run this
privileged command only against the reviewed isolated local/staging database.
Use separate source files per owner, or create routes through the operator
workflow, when a file contains routes for different operators.

6. Review records in `/admin/geography` and `/routes` as an administrator.
   Verify each hierarchy record and stop against its evidence; verify the
   route and each ordered route stop, and verify GPS evidence for every
   supplied coordinate. Then approve eligible routes. Imports never mark
   geography, stops, routes, or GPS as verified/approved.

**Ownership safeguards:** without the explicit option, imported route
candidates remain unowned. When specified, the command accepts only an active,
approved operator profile; rejects assignment to a route owned by another
operator; and will not assign an unowned route with existing admin decisions
or journeys. Existing ownership is not silently changed. Assignment does not
verify or approve routes. A journey still requires an eligible approved route
owned by the same operator as its bus.

The import commands write to the database selected by Django settings. Do not
run them against production without an approved data-change plan, verified
source files, backup, and administrator review. See
[backend/data/README.md](../backend/data/README.md) for existing source notes.

## Security and concurrency findings

- JWT access tokens default to 15 minutes; refresh tokens to 7 days.
  Refresh rotation and blacklist-after-rotation are enabled. The backend
  checks the signed user subject and active account. Cookie-mode and legacy
  bearer-mode refresh both rotate and blacklist the old refresh token.
  Regression tests cover cookie CSRF, HttpOnly cookie issuance, rotation,
  logout without an access token, legacy bearer refresh/logout, inactive
  accounts, identity mismatch, and token reuse rejection.
- The current React client holds the access token in module memory and stores
  the refresh token in an HttpOnly cookie at `/api/`. A migration shim reads
  old `bta_access_token`/`bta_refresh_token` localStorage keys once and removes
  them; do not treat that one-time legacy migration as protection against an
  XSS that executes before the bundle. API requests using the cookie transport
  require a CSRF token and the `X-Refresh-Token-Transport: cookie` header.
  Older API clients that omit the header retain the compatible JSON refresh
  token behavior, which is a remaining legacy exposure surface.
- The cookie refresh/logout flow has focused `APIClient(enforce_csrf_checks=True)`
  coverage. Refresh tokens rotate and old tokens fail. Invalid/expired 400/401
  responses clear client credentials; transient network/5xx failures preserve
  them for retry. Password login ignores bearer authentication, while cookie
  refresh and logout skip it, allowing an expired bearer access token to
  coexist with login and refresh-cookie revocation. Legacy bearer refresh
  still authenticates the bearer and checks refresh-token identity. The
  client uses an in-tab queue and the Web Locks API where available to
  coordinate refreshes across tabs. Browsers without Web Locks retain only the
  in-tab queue, so a cross-tab rotation race remains possible. Browser login
  was not tested.
- Logout always attempts server revocation, clears client state in `finally`,
  and surfaces a warning if the API request fails. On a network outage the
  browser cannot revoke an HttpOnly cookie; it may remain usable until expiry
  or a later successful logout. Cookie-mode logout is CSRF-protected and can
  blacklist its cookie without an access token. Legacy logout remains
  authenticated and only blacklists a token belonging to that user.
- Failed-login limits are 5 per normalized IP/email and 15 per IP in a
  300-second window. Successful login clears the IP/email counter. Django
  `LocMemCache` is retained only for `DEBUG=True`; when `DEBUG=False`, settings
  require `REDIS_URL` and use Django's Redis cache for login limits and DRF's
  60/hour anonymous and 300/hour authenticated throttles. The counter
  increment is atomic for the configured backend, but threshold reads and
  failed-login increments are separate operations; concurrent bursts can
  exceed a configured threshold. This environment has `DEBUG=True`, SQLite,
  and `LocMemCache`; no Redis service or production URL is available. With
  `DEBUG=False`, missing `REDIS_URL` raises `ImproperlyConfigured`. Pointing
  the configured Redis cache at the unavailable local Redis port raised a
  connection error instead of falling back to process-local memory. Shared
  cache rate limiting was not tested; do not claim deployed distributed
  throttling until Redis is configured and exercised in the target environment.
- Reproducible Redis rate-limit test (not run here): use a disposable Redis
  instance/database (for example DB 15), never a production endpoint; override
  settings in the PowerShell process and point Django at a fresh SQLite file:

```powershell
Set-Location C:\Bus_trip_aleart\BusTripAlert_Project\backend
$testDir = Join-Path $env:TEMP ("bta-redis-smoke-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $testDir | Out-Null
$dbPath = (Join-Path $testDir 'db.sqlite3').Replace('\', '/')
$env:DEBUG = 'False'
$env:SECRET_KEY = 'local-only-test-key'
$env:SECURE_SSL_REDIRECT = 'False'
$env:ALLOWED_HOSTS = '127.0.0.1,localhost'
$env:DATABASE_URL = "sqlite:///$dbPath"
$env:REDIS_URL = 'redis://127.0.0.1:6379/15'
$env:LOGIN_RATE_LIMIT_MAX_ATTEMPTS = '5'
$env:LOGIN_RATE_LIMIT_WINDOW_SECONDS = '300'
.\.venv\Scripts\python.exe manage.py migrate --noinput
```

  From this same PowerShell process, start both servers so they inherit these
  process-local overrides:

```powershell
$python = (Resolve-Path .\.venv\Scripts\python.exe).Path
$server1 = Start-Process -FilePath $python -ArgumentList 'manage.py runserver --noreload 127.0.0.1:8001' -WorkingDirectory $PWD.Path -PassThru
$server2 = Start-Process -FilePath $python -ArgumentList 'manage.py runserver --noreload 127.0.0.1:8002' -WorkingDirectory $PWD.Path -PassThru
$email = "rate-smoke-$([guid]::NewGuid().ToString('N'))@example.invalid"
$body = @{ email = $email; password = 'Not-A-Real-Password-For-Rate-Test' } | ConvertTo-Json -Compress
1..5 | ForEach-Object {
  & curl.exe -sS -o NUL -w '%{http_code}\n' -H 'Content-Type: application/json' --data-binary $body 'http://127.0.0.1:8001/api/v1/accounts/token/'
}
& curl.exe -sS -o NUL -w '%{http_code}\n' -H 'Content-Type: application/json' --data-binary $body 'http://127.0.0.1:8002/api/v1/accounts/token/'
```

  Wait until both servers have started before sending requests. Expect five
  `401`s then `429`. The random nonexistent identity avoids account creation;
  a `401` on the sixth indicates that the counter was not shared. This writes
  only to the disposable SQLite file and isolated Redis DB. Stop the two
  server processes using the returned `$server1.Id` and `$server2.Id`, then
  remove only the generated temp directory after verifying its path.
- CORS and CSRF origins are explicit settings, credentials are enabled only
  for configured origins, refresh/session cookies are HttpOnly and SameSite
  Lax by default, and production (`DEBUG=False`) enables secure cookies, HTTPS
  redirect, and HSTS. The CSRF endpoint returns a masked token for the client
  header. Production must set exact CORS/CSRF origins and use HTTPS. For
  cross-site frontend/API deployment, configure `JWT_REFRESH_COOKIE_SAMESITE=None`,
  `JWT_REFRESH_COOKIE_SECURE=True`, exact credentialed CORS origins, and
  matching trusted CSRF origins; do not use wildcard origins with credentials.
- Operator ownership and role gates are enforced by APIs; approved status is
  required for operational writes. Public route and journey endpoints also
  recheck current operator approval and account activity, and journey exposure
  requires the schedule, route, and bus to share the same operator. Suspended
  or deactivated operators' routes remain owned and preserve admin decisions
  but are no longer exposed as operational service. Explicitly unassigned,
  eligible route candidates remain unowned and discoverable. No tracked `.env`,
  database, PEM, or key file was found; no secret values were read or reported.
- Current local configuration resolves to SQLite with `DEBUG=True`. The
  repository optionally supports PostgreSQL via `DATABASE_URL` and includes
  `psycopg`.
  Schedule create/update use `transaction.atomic()` and
  `select_for_update()` on the bus row. This is a row lock on PostgreSQL, but
  `PostgreSQLScheduleConcurrencyTests` exercises two overlapping concurrent
  journey creates using independent request threads. That test is skipped on
  SQLite and no PostgreSQL service was available to run it, so concurrency safety is
  **not verified or claimed**. SQLite ignores `select_for_update`; sequential
  overlap validation passes.
- Reproducible isolated PostgreSQL command (not run here): provide a disposable
  PostgreSQL instance and a dedicated base test database/user with permission
  to create and drop Django's temporary test database. Set environment
  overrides in PowerShell; do not edit `.env` or use a production URL:

```powershell
Set-Location C:\Bus_trip_aleart\BusTripAlert_Project\backend
$env:DEBUG = 'True'
$env:SECRET_KEY = 'local-only-test-key'
$env:REDIS_URL = ''
$env:DATABASE_URL = 'postgresql://<test-user>:<url-encoded-password>@127.0.0.1:5432/bustripalert_concurrency'
.\.venv\Scripts\python.exe manage.py test apps.routes.tests.PostgreSQLScheduleConcurrencyTests
```

  `manage.py test` creates/migrates/drops the test database; verify the
  configured connection is the disposable service before running. The
  PostgreSQL-only test skips when the selected backend is SQLite.
- The `tracking` app's model/view files are placeholders and its URL patterns
  are empty. Customer APIs return `live_tracking_available: false`; the UI
  explicitly warns that running status is operator-entered, not GPS-derived.
  Live tracking requires a real provider/device, authorized bus-to-device
  mapping, documented authenticated telemetry ingestion with timestamped
  coordinates, and stale/invalid reading handling. None is configured.
- The booking app contains saved `JourneyRequest` stop selections, not tickets
  or seat reservations. Bus capacity is stored, but no seat inventory or
  reservation transaction exists.
- Saved journey-request APIs require a passenger role. Repeating the same
  ordered pickup/destination pair returns the existing saved request rather
  than inserting another row. The view locks the user's row inside a
  transaction where supported; no unique constraint or migration was added.
  Concurrent duplicate behavior has not been tested against PostgreSQL.
- Live GPS telemetry and seat reservation/ticketing are not implemented or
  included in the verified Stage 1–7 scope; do not treat them as completed
  features or add them without explicit requirements and external integration
  details.

## Verification snapshot (2026-12-17)

- Final full-suite rerun used Python 3.14 resolved from `PATH` and ran 160 tests
  in 393.761 seconds: 159 passed and one
  PostgreSQL-only concurrency test was skipped on SQLite. Focused cookie/bearer
  authentication tests passed (13); a 16-test auth and operator-visibility
  regression run also passed. Route ownership/import tests passed (4), and the
  isolated Stage 6–7 admin-to-customer workflow passed (1).
- Focused `python manage.py test apps.bookings.tests` passed all 4 tests,
  covering passenger-only read/write access, duplicate idempotency, demo
  request ownership, and invalid stop pairs.
- An intermediate 121-test focused run had one failure because a provisional
  route filter hid an eligible unassigned route (119 passed, 1 failed, 1
  PostgreSQL skip). The filter was narrowed; the unassigned-route test and
  suspended/deactivated-operator regressions passed in the final 16-test
  targeted run and in the full suite.
- The final Django system check and migration-drift check passed. Geography
  validation passed for 11 source records; route validation found 0 route
  candidates and 0 route-stop records. The frontend production build passed
  (126 modules); no frontend test or lint scripts are configured. These
  source files do not supply operational routes, verified stops, or live GPS.
- This environment uses SQLite with `DEBUG=True`. Local Redis and PostgreSQL
  services are unavailable; Docker CLI and tracked Docker/Compose setup are
  also absent. Production mode requires `REDIS_URL`; without it
  Django refuses startup, and an unavailable Redis endpoint fails explicitly
  rather than falling back to process-local cache. Shared-cache behavior and
  PostgreSQL concurrency were not verified. The PostgreSQL-only test is
  skipped against SQLite. The integrated browser reached the frontend and
  backend health endpoint, rendered login, redirected unauthenticated
  admin/operator/passenger dashboard requests to login, and returned 401 for
  the protected profile API. No documented/provided test credentials were
  available, so authenticated login/logout/refresh and role tests were not run.
  Unauthenticated app startup logged two HTTP 400 console responses; no
  successful refresh was inferred. The shared browser page in the current
  follow-up returned `chrome-error://chromewebdata/`; no live UI verification
  of the additional dashboard/search changes was possible.

See [IMPLEMENTATION_REPORT.md](./IMPLEMENTATION_REPORT.md) for individual
commands, durations, and exact results.

## Manual end-to-end readiness flow (not demonstrated)

This is the safe acceptance flow for a dedicated local/staging environment;
the manual flow against authoritative operational data has **not** been run.
An automated end-to-end API test,
`JourneyManagementAPITests.test_operator_to_customer_journey_workflow_with_verified_test_fixtures`,
does exercise admin operator approval, operator bus creation, admin route and
stop verification/approval, journey creation, customer search, journey
details, and ordered stops. Its source URLs and geography are test-only
fixtures and are not evidence of real-world service readiness. The missing
authoritative route and stop evidence blocks operational use:

1. **Admin approval:** create/register an operator profile and approve it from
   `/dashboard/admin` (or `POST /api/v1/operators/profiles/{id}/approve/`).
   This stage is implemented and tested, but use a disposable/staging account.
2. **Operator login:** sign in at `/login` using the approved operator. Confirm
   the operator dashboard/workspace is available.
3. **Bus creation:** open `/fleet-routes` and create an active bus owned by
   this operator. The backend must reject a pending operator or another
   operator's bus.
4. **Route eligibility:** first load reviewed authoritative geography to the
   isolated database and have an admin verify its hierarchy and at least 15
   distinct stops, with evidence. The operator can create a route draft at
   `/routes` using those stops. Alternatively, an authorized administrator
   can import a route file using `--operator-license-number` only if all
   routes in that file belong to that already approved operator. The operator
   adds/receives ordered stops and endpoints; an admin verifies route/stop
   source evidence and approves it.
   Supplied coordinates additionally need GPS provenance and admin GPS
   verification; route geometry is optional, but if supplied needs independent
   verification. This step is **currently blocked** by only two unverified
   bus-stop candidates and empty route/route-stop JSON files. Route JSON imports
   create unowned candidates by default. Explicit owner assignment is
   available only through the validated import option described above.
5. **Journey creation:** open `/dashboard/operator/journeys`; choose the
   operator's active bus, their approved eligible route, boarding and later
   destination stops, then submit a valid schedule. This is **blocked until
   step 4** supplies/approves eligible route data.
6. **Customer search:** open `/journeys`, select verified route stops and
   journey date, search, and confirm the journey appears. This is also blocked
   until step 5 has an actual eligible journey.
7. **Journey details:** open the returned `/journeys/{id}` link and verify bus,
   route, section, schedule, status, and ordered stop highlighting. Also
   blocked until eligible real journey data exists.

No claim is made that this complete manual flow works until it is run against
reviewed data in an isolated environment. The backend suite covers synthetic
test fixtures for individual behaviors; those fixtures are not operational
master data.

## Verification

See [IMPLEMENTATION_REPORT.md](./IMPLEMENTATION_REPORT.md) for the exact final
commands and results. No production import, commit, push, database reset, or
migration reset was performed.
