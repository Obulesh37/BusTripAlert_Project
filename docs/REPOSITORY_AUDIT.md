# Repository Audit

Audit date: 2026-12-16

## Status summary

| Feature | Status | Evidence |
|---|---|---|
| Stage 1 | PASS | Django/React split, SQLite defaults, environment examples, migrations, and README setup instructions are present. |
| Stage 2 | PASS | 116 Django tests passed, including authentication and role/permission coverage. |
| Stage 3 | PENDING DATA | 11 geography candidates validate; no bundled candidate is administrator-verified and public APIs require verification. |
| Stage 4 | PENDING DATA | Route and route-stop JSON files contain no eligible route data. Validation reports 0 routes and 0 route-stop records. |
| Stage 5 | PASS | Bus/fleet CRUD, operator ownership, cross-operator restrictions, inactive-bus rules, and approved-route restrictions are implemented and covered by passing tests. |
| Security | PASS | No private `.env`, database, virtual environment, or secret file is tracked. `.env.example` contains placeholders only. |
| Backend tests | PASS | `python manage.py test`: 116 tests passed. |
| Frontend build | PASS | `npm ci` and `npm run build` completed successfully. |
| Fresh clone | PASS | README contains separate Windows PowerShell backend/frontend setup, SQLite migration, data import, superuser, and server instructions. |
| GitHub Actions | PASS | `.github/workflows/ci.yml` runs Django checks/tests and the frontend build on pushes and pull requests to `main`. |

## Completed functionality

- Django REST and session authentication, JWT refresh/logout, role dashboards, operator approval, and backend role permissions.
- Geography hierarchy models, candidate provenance, verification state, idempotent imports, and public verified-record filtering.
- Route models, ordered stops, approval state, 15-stop eligibility, verification/GPS provenance, and import-preservation workflows.
- Bus/fleet models and APIs with operator isolation, unique registration numbers, capacity validation, route assignment validation, and soft deactivation.
- React routing, authentication context, protected routes, geography/route/bus/fleet screens, and backend API integration.

## Confirmed gaps

### Real-world source data

- Geography: 11 bundled candidates are sourced candidates and remain unverified.
- Routes: shared route JSON datasets are empty.
- Required action: obtain authoritative route timetables and ordered stops, add evidence URLs/notes, and let an administrator verify and approve records.
- No fabricated geography or route evidence was added.

### CI

- Added a GitHub Actions workflow for backend checks/tests and frontend install/build.
- Workflow evidence is local file implementation only until a push or pull request executes it on GitHub.

### Optional future modules

Bookings, live tracking, notifications, payments, support, and some admin_panel functionality remain future modules. This is documented in the README and is not a regression of the implemented stages.

## Duplicate or generated files

- Generated `node_modules`, `.venv`, `db.sqlite3`, `__pycache__`, and `frontend/dist` are ignored.
- Existing demo/seed management commands are clearly marked as unverified development data and do not satisfy public geography or route approval requirements.
