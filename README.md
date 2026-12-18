# BusTripAlert

**Smart Bus Boarding Alert System**

BusTripAlert is a Django and SQLite web platform for passengers, bus operators, and platform administrators. The implementation includes authentication, role-based dashboards, shared geography, and route-master workflows.

**Shared data status (2026-12-16):** A small, partial geography candidate set is bundled from ISO 3166-1 and OpenStreetMap (11 records covering India, Andhra Pradesh/Telangana, two districts/cities, two Hyderabad localities, and two Hyderabad bus-stop candidates). All geography remains unverified. Route JSON files are empty because no sufficiently sourced APSRTC/TSRTC route timetable and ordered stops were available. There are no verified bus stops or approved routes. Coverage, provenance, and limitations are documented in [backend/data/README.md](backend/data/README.md).

---

## Stages 1–7 Status

The application workflows and test fixtures cover the requested stages, but
the project is **not fully complete for real-world service**: verified
geography and sourced route/stop data are unavailable. No synthetic location
or GPS data is presented as real or approved.

| Stage | Name | Status |
|---|---|---|
| 1 | [Project Setup and Architecture](docs/STAGE_1_PROJECT_SETUP.md) | COMPLETED |
| 2 | [Authentication and Role Management](docs/STAGE_2_AUTHENTICATION_AND_ROLES.md) | COMPLETED |
| 3 | [Geography Master Database](docs/STAGE_3_GEOGRAPHY.md) | BLOCKED — authoritative geography coverage and administrator-verified records are unavailable |
| 4 | [Approved Routes, 15+ Stops and GPS](docs/STAGE_4_ROUTES.md) | BLOCKED — no authoritative route timetable or verified 15-stop route data is available |
| 5 | [Fleet and Bus Management](docs/STAGE_5_FLEET_AND_BUS_MANAGEMENT.md) | COMPLETED — implementation and backend tests pass |
| 6 | [Journey Management](docs/STAGE_6_JOURNEY_MANAGEMENT.md) | IMPLEMENTED — workflow tests pass with test fixtures; operational use depends on Stage 4 data |
| 7 | [Customer Search and Bus Discovery](docs/STAGE_7_CUSTOMER_SEARCH.md) | IMPLEMENTED — search workflow tests pass with test fixtures; no real eligible journeys are available |

`COMPLETED` is reserved for stages whose implementation and verification
criteria pass. Stages 3–4 are not complete, and Stages 6–7 cannot serve real
journeys until reviewed route data is supplied. See the [final Stage 1–7
verification report](FINAL_STAGE_1_TO_7_VERIFICATION_REPORT.md) and the
individual [stage documentation](docs/).

---

## Features Implemented

### Authentication

- Email and password login
- Public passenger registration
- Secure logout
- Forgot-password and reset-password flow
- Change-password flow
- Remember-me session control
- Login brute-force protection
- Django password hashing and validation
- CSRF and secure cookie protection
- Inactive-account login restriction

### Role-Based Access

The project has four implemented roles:

| Role | Access |
|---|---|
| **Passenger** | Passenger dashboard, profile, and password management |
| **Operator** | Operator dashboard, profile, and password management |
| **Admin** | Admin dashboard, user management, operator management, account creation, and Django Admin |
| **Demo** | Protected internal demo login and demo status workspace |

Public registration always creates a passenger account. Operator and admin accounts must be created through authorized administrative workflows.

### Dashboards

- Separate passenger, operator, and admin dashboards
- Responsive Bootstrap 5 sidebar layout
- Role information and account status
- Admin statistics for total users, passengers, operators, and active accounts
- Recent-user and role-based account views

### Administrator Tools

- Search users by name or email
- Filter users by role and account status
- Create passenger, operator, or admin accounts
- Activate or deactivate accounts
- Protect the current admin account from self-deactivation
- Access Django's built-in administration interface

### REST API

The project includes Django REST Framework endpoints for:

- Passenger registration
- Session login and logout
- Profile retrieval and update
- Password change
- Admin-only user directory retrieval
- Operator registration, approval, bus, and fleet management
- Geography search, location lists, and approved pickup points
- Route search, details, ordered stops, maps, eligibility, verification, and approval
- Operator journey management and public customer journey discovery

The versioned API is mounted under `/api/v1/`. Existing unversioned API routes remain available for compatibility.

### Geography and Route Master (Stages 3–4)

- State, district, city/town/village, locality/area/colony, and bus-stop models with parent validation and duplicate protection.
- Admin geography CRUD and explicit verification with named source URLs, verification notes, and verifier identity; coordinate-bearing records require separate named GPS provenance.
- Public geography APIs expose active, administrator-verified records only.
- `validate_geography_data` and `import_geography_data` validate and import the version-controlled JSON candidates idempotently; they never mark records verified or pickup-approved. An administrator must review and verify each hierarchy level before public use.
- Imported OpenStreetMap locations are candidate data only. Do not treat community mapping as official gazetteer, operator service, or administrator verification evidence.
- Route candidates, ordered route stops, named verification/GPS evidence, eligibility checks, and admin approval.
- Journey-eligible routes require at least 15 distinct verified ordered stops, at least 13 intermediates, matching endpoints, and GPS provenance for every supplied coordinate.
- Route map previews use verified route geometry or stop coordinates; the frontend does not invent coordinates.
- Legacy auto-approved seed routes were demoted because their route evidence and GPS provenance were not verifiable.
- `seed_route_candidates` creates 30 draft AP-to-Hyderabad examples without sourced stops, coordinates, or approvals. They are development examples, not genuine route data. Shared `routes.json` and `route_stops.json` are currently empty; no route meets the 15-stop eligibility threshold.

### Operator fleet and journey management (Stages 5–6)

- Operators manage only their own buses and fleets; operational writes require an approved operator profile.
- Operators create and edit journeys using their own active buses, approved eligible routes, and ordered boarding/destination stops on the selected route.
- Journeys validate route eligibility, stop ordering, future departure changes, arrival-after-departure timing, and bus schedule conflicts. Status changes follow `SCHEDULED` → `IN_PROGRESS` → `COMPLETED` (only after scheduled arrival), with cancellation available before completion; completed and cancelled states are terminal.
- Operator journey lists are paginated. Journey writes are transaction-scoped and lock the selected bus on databases that support row-level locking.
- Stage 6 uses the existing `TripSchedule` model; no duplicate journey table is created.

### Customer journey discovery (Stage 7)

- Public search uses verified geography bus stops, approved eligible routes, and actual `TripSchedule` records. Source/destination must appear in order and be covered by the scheduled route section.
- Search supports travel date, optional earliest departure time, bus name/registration, pagination, and All Buses, Running Now, and Upcoming filters.
- Running Now requires an explicit in-progress status within the scheduled departure/arrival window. There is no live vehicle GPS tracking; the UI and API indicate that limitation.
- Public journey detail and ordered stops are available at `/journeys/{id}`. Since the shared route master currently has no eligible route data, real search results require sourced route data to be reviewed and approved first.

#### Seeding local development/demo data

For SQLite-only local development and API testing, run:

```powershell
python manage.py seed_demo_data
```

The command is idempotent and creates a separate, deterministically named dataset: 2 demo states, 14 districts, 16 cities, 15 Hyderabad localities, 30 bus stops, 30 draft routes, and 450 ordered route-stop relationships. Every generated record is marked `DEMO_TEST_DATA`, `UNVERIFIED`, and `NOT APPROVED`; generated GPS values are synthetic development coordinates, not verified real-world data. Demo bus stops are not approved pickup points, and route geometry is left empty.

Public geography and route APIs intentionally do not publish these unverified records. Admin-only route views can inspect the seeded routes and their stop order, while eligibility and approval continue to fail until actual authoritative evidence is reviewed through the existing workflows. This dataset is for testing only and does not complete Stage 3 verification or Stage 4 route approval.

#### Importing the bundled GTFS-style CSV data

The repository includes a synthetic GTFS-style bus dataset at `backend/data/sample_gtfs/`. Import it idempotently with:

```powershell
Set-Location backend
python manage.py migrate
python manage.py import_gtfs_demo
```

The command imports agencies as demo operator profiles, routes, stops, trips, trip schedules, and cancellation/delay/detour alerts. All geography and route records remain `GTFS_DEMO_DATA`, unverified, and draft/pending. The sample has only three stops per route, so it does not satisfy the project's 15-distinct-stop route eligibility rule.

#### Importing geography source data

Use the existing SQLite database and the geography models. Prepare a UTF-8 CSV with exactly these columns:

```text
record_type,state_name,state_code,district_name,city_name,city_kind,locality_name,locality_kind,stop_name,stop_code,latitude,longitude,is_pickup,provenance,provenance_name,verification_notes,gps_provenance,gps_source_name,verification_status
```

Each row describes one entity. Use `record_type` values `state`, `district`, `city`, `locality`, or `stop`. Include the ancestor fields for the row: state rows require `state_name` and `state_code`; district rows also require `district_name`; city rows require `city_name` and `city_kind`; locality rows require both city fields plus `locality_name` and `locality_kind`; stop rows require the city fields and `stop_name` (locality fields are optional). Allowed city kinds are `CITY`, `TOWN`, and `VILLAGE`; locality kinds are `LOCALITY`, `AREA`, `COLONY`, and `NEIGHBORHOOD`.

`latitude` and `longitude` apply to the entity in that row and must be supplied together. If coordinates are supplied, include `gps_provenance` as an HTTP(S) source URL and `gps_source_name`. Every row also requires `provenance` (HTTP(S) source URL), `provenance_name`, `verification_notes`, and `verification_status=UNVERIFIED`. For stop rows, `stop_code` is optional and `is_pickup` accepts `true` or `false`. Leave inapplicable columns empty. Use real source evidence; do not copy test URLs or invent coordinates.

Import with:

```powershell
python manage.py import_geography path\to\authoritative-source.csv
```

Rows can be in any order; imports are transactionally validated and parents are resolved by their actual names, codes, kinds, and relationships. Re-running the same file is safe. Unverified records may be updated from the source file; verified records are preserved and conflicting identity data aborts the import. The importer accepts only `UNVERIFIED` status, never sets `is_verified` or `is_approved_pickup`, and requires administrators to verify state → district → city → locality → stop through the existing admin workflow.

### Authentication Endpoints

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/accounts/register/` | Public passenger registration |
| `POST /api/v1/accounts/register/operator/` | Public operator registration (pending approval) |
| `POST /api/v1/accounts/login/` | Session login and JWT issuance |
| `POST /api/v1/accounts/token/` | JWT issuance |
| `POST /api/v1/accounts/token/refresh/` | JWT refresh with rotation |
| `POST /api/v1/accounts/logout/` | Logout and refresh-token blacklist |
| `GET /api/v1/accounts/profile/` | Authenticated profile |
| `PATCH /api/v1/accounts/profile/update/` | Profile update |
| `POST /api/v1/accounts/change-password/` | Password change |
| `POST /api/v1/demo/login/` | Protected internal demo login |

Additional operator profile and approval endpoints are mounted under `/api/v1/operators/`.

### Future Module Boundaries

The repository contains separate Django application boundaries for:

- Passengers
- Bookings
- Live tracking
- Notifications
- Payments
- Support
- Admin panel
- Demo

Booking, live vehicle tracking, payment, notification, and support behavior is not yet implemented. GPS provenance and verified route-point mapping are implemented; live vehicle tracking is not.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django |
| REST API | Django REST Framework |
| Database | SQLite |
| Frontend | React, Vite, Axios, React Router 7 |
| Icons | Bootstrap Icons |
| Authentication | Django sessions, JWT access/refresh tokens, and custom email user model |
| Configuration | Python DotEnv |
| Cache | Local `LocMemCache`; shared Redis cache when configured |
| Testing | Django TestCase |

The clone workflow below was verified with Python 3.14.6, Node.js 24.18.0,
npm 11.16.0, Django 6.1.1, Vite 6.4.6, and React Router 7.18.7. Use Python
3.14.x and Node.js 24.x for the same tested setup; all Python package
versions are pinned in `backend/requirements.txt`.

---

## Project Structure

```text
BusTripAlert/
|-- backend/                Django REST API and server-rendered pages
|   |-- config/             Django project configuration
|   |-- apps/
|   |   |-- accounts/       Authentication, roles, dashboards, and APIs
|   |   |-- passengers/     Future passenger features
|   |   |-- operators/      Operator profiles and approval
|   |   |-- buses/          Fleet management
|   |   |-- geography/      Shared locations, bus stops, and verification APIs
|   |   |-- routes/         Route master, ordered stops, and schedules
|   |   |-- bookings/       Future bookings and QR tickets
|   |   |-- tracking/       Future live GPS tracking
|   |   |-- notifications/  Future alerts
|   |   |-- payments/       Future payment processing
|   |   |-- support/        Future support system
|   |   |-- admin_panel/    Future platform tools
|   |   `-- demo/           Demonstration module
|   |-- templates/          Shared and role-based HTML templates
|   |-- static/             CSS and JavaScript
|   |-- media/              Uploaded media files
|   |-- manage.py           Django command-line application
|   |-- requirements.txt    Python dependencies
|   `-- .env                Private backend environment configuration
`-- frontend/               React and Vite client application
```

---

## Database

The application uses SQLite and the custom Django user model `apps.accounts.models.User`.

The custom user table is `accounts_user`. Stage 3–4 also uses geography tables for states, districts, cities, localities, and bus stops, plus route, route-stop, and trip-schedule tables. Verification records include the administrator, time, source provenance, and (where supplied) GPS provenance.

The user table stores:

- Name
- Email
- Phone number
- Role
- Password hash
- Active status
- Staff status
- Superuser status
- Date joined
- Last login

The SQLite database is stored at `backend/db.sqlite3`. Database credentials are not required.
Each teammate creates a separate local SQLite database. GitHub synchronizes the
code and committed JSON master datasets, not live user accounts, transactions,
or other database records. The SQLite runtime database is ignored by Git.

---

## Security

- Unique, normalized email addresses
- PBKDF2 password hashing through Django
- Django password validation
- Email-based authentication
- Server-side role checks
- DRF permission classes
- Login attempt limits
- CSRF protection
- Browser access tokens remain in memory; the new frontend keeps rotating
  refresh tokens in an HttpOnly cookie and attaches a CSRF token to cookie
  authentication requests.
- Legacy clients that do not send the cookie-transport header retain the
  existing JSON refresh-token API for compatibility; upgrade clients to use
  the shared frontend API service.
- Production (`DEBUG=False`) requires `REDIS_URL` so login and DRF throttles
  can share cache state across workers. The local development cache is
  process-local and is not suitable for multi-worker rate limiting.
- HTTP-only session cookies
- SameSite cookie policy
- Secure production cookies
- HTTPS redirect in production
- Public registration privilege-escalation prevention
- Profile fields restricted to name and phone number

---

## Quick Start

### Requirements

Install Git for Windows, Python 3.14.x, and Node.js 24.x (which includes npm).
Confirm the commands are available:

```powershell
git --version
py -3.14 --version
node --version
npm --version
```

### Clone and configure the backend

Run these commands from the directory where you want the repository:

```powershell
git clone https://github.com/Obulesh37/BusTripAlert_Project.git
Set-Location BusTripAlert_Project
Set-Location backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Replace the `SECRET_KEY` placeholder in `backend/.env` with a unique random
value. Generate one locally with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Copy the result directly into the local `.env`; do not share or commit it.
`SECRET_KEY` is required. The example enables `DEBUG=True`, sets local HTTP
origins, and disables HTTPS redirect for the Django development server. Keep
these settings for local development only. SQLite is the default and needs no
extra database service or credentials. `DATABASE_URL` and
`SQLITE_DATABASE_PATH` are optional deployment/database overrides.

The `.env` file is ignored by Git. Never put private credentials in
`.env.example`; edit only your local `.env`.

Django reads `backend/.env` using `python-dotenv`; operating-system
environment variables take precedence. `SECRET_KEY` is the only required
setting. The example provides local defaults for these other settings:

| Variable | Purpose |
|---|---|
| `DEBUG` | `True` for local development; set `False` in production. |
| `ALLOWED_HOSTS` | Django host names; defaults to localhost addresses. |
| `CSRF_TRUSTED_ORIGINS` | Allowed browser origins for CSRF-protected requests. |
| `CORS_ALLOWED_ORIGINS` | Vite origins allowed to call the API. |
| `SECURE_SSL_REDIRECT` | `False` for the HTTP-only local development server. |
| `DATABASE_URL` | Optional PostgreSQL or SQLite URL; SQLite is the default. |
| `SQLITE_DATABASE_PATH` | Optional SQLite file path override. |
| `EMAIL_BACKEND` | Console mail backend for local password-reset testing. |
| `INTERNAL_DEMO_LOGIN_KEY` | Optional secret only when internal demo login is enabled. |

### Initialize the local database and shared datasets

Still in `backend/`, run:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py validate_geography_data
python manage.py import_geography_data
python manage.py validate_route_data
python manage.py import_route_data
```

The imports read committed JSON files under `backend/data/`, not another
teammate's database. They are repeatable, preserve administrator decisions,
and do not approve or verify candidates. The current geography dataset is a
small sourced sample; the route JSON files are empty because no suitable
source data was available. No candidate becomes public until an administrator
verifies it.

### Create an administrator account

```powershell
python manage.py createsuperuser
```

This account can sign in to Django Admin at `http://127.0.0.1:8000/admin/`.
Customer registration creates passenger accounts; operator registration
creates a pending application that an administrator must approve or reject.

### Start the backend

```powershell
python manage.py runserver 127.0.0.1:8000
```

Confirm the health endpoint at `http://127.0.0.1:8000/api/v1/health/`.
Keep this PowerShell window open; press `Ctrl+C` to stop the server.

### Install and start the frontend

Open a second PowerShell window in the directory that contains the cloned
`BusTripAlert_Project` folder, then run:

```powershell
Set-Location BusTripAlert_Project
Set-Location frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://127.0.0.1:5173/`).
The frontend API base URL must remain `http://127.0.0.1:8000` for the local
Django development server. Restart Vite after changing `frontend/.env`.
Press `Ctrl+C` in the frontend window to stop it.

If PowerShell blocks activation of the virtual environment, do not weaken the
computer's execution policy. From `backend/`, use the virtual environment's
Python executable directly instead of `python` for pip and Django commands:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### Stop and restart

Press `Ctrl+C` separately in each server window. To restart, use these
commands in separate PowerShell windows opened at the repository root.

Backend:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8000
```

Frontend:

```powershell
Set-Location frontend
npm run dev
```

Dependencies and the local database do not need to be reinstalled or recreated.

### Tests and production build

From `backend/`:

```powershell
python manage.py test
```

From `frontend/`:

```powershell
npm run build
```

The build output is written to the ignored `frontend/dist/` directory.

### Common setup issues

- **`SECRET_KEY` is required:** copy `backend/.env.example` to
  `backend/.env`, set a unique key, and run Django commands from `backend/`.
- **Missing Django module:** activate `backend/.venv` and run
  `python -m pip install -r requirements.txt`.
- **`npm ci` cannot find a lockfile:** run it from `frontend/`, where
  `package-lock.json` is located.
- **Django redirects local HTTP to HTTPS:** for local development use
  `DEBUG=True` and `SECURE_SSL_REDIRECT=False` in `backend/.env`; do not set
  the frontend API URL to HTTPS. The local Django development server supports
  HTTP only.
- **Browser CORS/CSRF errors:** use the listed local addresses and preserve
  the `http://localhost:5173` and `http://127.0.0.1:5173` origins in the
  backend environment.
- **Port already in use:** stop the other process using port 8000 (backend)
  or 5173 (Vite), or choose a free port and update the corresponding allowed
  origins/API URL.
- **No bus stops or routes appear publicly:** imported shared data is
  intentionally unverified and unapproved; review and approve records through
  the administrator workflows before public use.

---

## Main URLs

| URL | Description |
|---|---|
| `/` | Login or role-dashboard redirect |
| `/accounts/register/` | Passenger registration |
| `/accounts/login/` | Login |
| `/accounts/profile/` | User profile |
| `/accounts/change-password/` | Password change |
| `/accounts/forgot-password/` | Password reset request |
| `/dashboard/passenger/` | Passenger dashboard |
| `/dashboard/operator/` | Operator dashboard |
| `/dashboard/operator/journeys` | Operator journey management |
| `/dashboard/admin/` | Admin dashboard |
| `/dashboard/admin/users/` | User management |
| `/dashboard/admin/operators/` | Operator directory |
| `/dashboard/admin/users/create/` | Create user or operator accounts |
| `/geography` | Shared database-backed location search and map preview |
| `/routes` | Route search, ordered stops, eligibility, and route maps |
| `/journeys` | Customer bus and journey search |
| `/journeys/{id}` | Customer journey details and ordered stops |
| `/admin/geography` | Admin geography CRUD and evidence verification |
| `/admin/` | Django administration |
| `/api/v1/health/` | Versioned backend health and SQLite connectivity check |
| `/api/v1/accounts/` | Versioned accounts REST API |
| `/api/v1/operators/` | Versioned operator profile and approval REST API |
| `/api/v1/buses/` | Operator bus and fleet REST API |
| `/api/v1/geography/` | Shared geography, location search, and approved pickup APIs |
| `/api/v1/routes/` | Route master, search, stop, map, eligibility, and approval APIs |
| `/api/v1/operator/journeys/` | Operator-owned journey list/create/detail/update APIs |
| `/api/v1/journeys/search/` | Public customer journey search |
| `/api/v1/journeys/{id}/` | Public journey details |
| `/api/v1/journeys/{id}/stops/` | Public ordered journey stops |
| `/api/v1/demo/` | Protected internal demo REST API |

---

## Running Tests

From `backend/`, run the complete Django system and test suite:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

From `frontend/`, install the exact locked dependency set and create a
production build:

```powershell
npm ci
npm run build
```

## Deployment and Database Persistence

Local development uses `backend/db.sqlite3` by default. It is intentionally not
committed. Do not deploy SQLite on an ephemeral filesystem if users or master
data must survive restarts.

For a persistent SQLite deployment, set `SQLITE_DATABASE_PATH` to a path on a
persistent disk or volume. The database directory must exist and be writable:

```text
SQLITE_DATABASE_PATH=/var/lib/bustripalert/db.sqlite3
```

For a PostgreSQL deployment, set `DATABASE_URL`, for example:

```text
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE
```

Install `backend/requirements.txt` in the deployment environment. Run migrations
and initialization as release steps:

```powershell
python manage.py migrate --noinput
python manage.py initialize_project
```

Never commit the deployment database or secrets. A production database URL
must be supplied only through hosting environment variables.

