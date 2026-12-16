# Repository Audit: Stages 1–7

Audit follow-up: 2026-12-17

The original 15-stage plan is not in the repository. Existing test comments and
documentation use different stage labels than this request. The component
results below therefore use the labels explicitly requested here; they do not
claim to reconstruct the missing plan. Stage 8 was not started.

## Stage and component results

| Stage / component | Status | Evidence | Fixes in this audit | Remaining blockers |
|---|---|---|---|---|
| Stage 1: project foundation | PASS | Django/React structure, environment examples, migration checks, and setup docs are present. | Setup copy commands now preserve an existing `.env`. | GitHub Actions was not executed remotely. |
| Stage 2: existing auth/RBAC foundation | PASS | Account, JWT, permission, and CORS tests are present and included in the backend suite. | See Stage 3 and security findings. | Official stage mapping cannot be confirmed without the plan. |
| Stage 3: authentication (requested scope) | PARTIAL | Email/password, sessions, JWT access/refresh, rotation, blacklist logout, inactive-user checks, cookie/CSRF tests, and login throttling tests exist. | New frontend uses memory-only access tokens, HttpOnly rotating refresh cookie transport, CSRF token headers, and preserves tokens on transient refresh errors; cookie logout can revoke without a live access token and surfaces API failure. Redis cache is supported and required when `DEBUG=False`. | Legacy API callers can still use JSON refresh tokens; production Redis is not configured/verified here. Rate-limit checks can exceed thresholds during concurrent bursts. No frontend test runner is configured. |
| Stage 4: buses | FIXED | Bus CRUD, active/capacity/route validation, ownership, fleet assignment, and deactivation tests exist. | Detail PATCH/PUT/DELETE now require an approved operator, while preserving admin access; regression test covers pending operators and admin access. | No separately configured concurrent bus/schedule test database. |
| Stage 4: operators | PASS | Atomic operator registration defaults to pending; owner isolation, admin approval, self-approval prevention, and approval gating are tested. | No additional operator-model change required. | Real operator identities/credentials are not bundled and must be onboarded through approved workflows. |
| Stage 4: routes | PARTIAL | Route verification/approval requires evidence and eligibility; route APIs filter public lists/maps/details. | Public route-stop listing hides ineligible routes. `import_route_data --operator-license-number` explicitly assigns a batch to an active, approved operator and rejects conflicting, admin-decided, or journey-used ownership. | `routes.json` is empty; authoritative route evidence and route ownership authorization are absent. |
| Stage 4: stops | PARTIAL | Geography hierarchy, source verification, ordered route stops, GPS evidence, and the 15-stop rule have tests. | Operator-less route access no longer raises an attribute error. | `route_stops.json` is empty; only two unverified shared bus-stop candidates exist. |
| Stage 5: buses/fleets | PASS | Operator-owned fleet CRUD, bus assignment, cross-operator isolation, and inactive-bus rules are tested. | The missing approval gate on bus/fleet detail writes is fixed above. | Requires an approved operator profile for operational writes. |
| Stage 6: journeys | PARTIAL (data-blocked) | Uses `TripSchedule`; APIs validate owner, eligible route, route-section stops, schedules, statuses, and conflicts. A full endpoint workflow test passes with test-only fixtures. | Corrected status transitions, completion timing, ownership, conflict handling, pagination, and local datetime edits. | No eligible approved route data exists for a real operator-created journey. SQLite cannot verify row-lock concurrency. |
| Stage 7: customer discovery | PARTIAL (data-blocked) | Search/details/stops filter eligible schedules, ordered sections, dates, status, bus identifiers, and pagination. The fixture workflow reaches customer search/details/stops. | Route-stop endpoint eligibility is consistent with public route detail/search. | No real eligible journey data; verified live GPS tracking is not implemented. |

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
  them for retry. The client uses an in-tab queue and the Web Locks API where
  available to coordinate refreshes across tabs. Browsers without Web Locks
  retain only the in-tab queue, so a cross-tab rotation race remains possible.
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
  exceed a configured threshold. No Redis service/production URL was supplied
  or tested, so multi-process behavior is supported by configuration but not
  demonstrated. Do not claim deployed distributed throttling until Redis is
  configured and tested in the target environment.
- CORS and CSRF origins are explicit settings, credentials are enabled only
  for configured origins, refresh/session cookies are HttpOnly and SameSite
  Lax by default, and production (`DEBUG=False`) enables secure cookies, HTTPS
  redirect, and HSTS. The CSRF endpoint returns a masked token for the client
  header. Production must set exact CORS/CSRF origins and use HTTPS. For
  cross-site frontend/API deployment, configure `JWT_REFRESH_COOKIE_SAMESITE=None`,
  `JWT_REFRESH_COOKIE_SECURE=True`, exact credentialed CORS origins, and
  matching trusted CSRF origins; do not use wildcard origins with credentials.
- Operator ownership and role gates are enforced by APIs; approved status is
  required for operational writes. Public route and journey endpoints expose
  only approved/eligible data. No tracked `.env`, database, PEM, or key file
  was found; no secret values were read or reported.
- Current local configuration resolves to SQLite with `DEBUG=True`. The
  repository optionally supports PostgreSQL via `DATABASE_URL` and includes
  `psycopg`.
  Schedule create/update use `transaction.atomic()` and
  `select_for_update()` on the bus row. This is a row lock on PostgreSQL, but
  no PostgreSQL concurrency test or production database target is configured.
  SQLite ignores `select_for_update`; sequential overlap validation passes,
  but concurrency safety is **not verified or claimed**.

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
