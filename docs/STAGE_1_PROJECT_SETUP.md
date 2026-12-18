# Stage 1 - Project Setup and Architecture

**Status: COMPLETED.** The Django backend and React/Vite frontend are in
separate directories, environment examples and dependency manifests are
tracked, and SQLite remains the default local database.

## Project layout and configuration

- `backend/` contains the Django project, REST API, applications, migrations,
  templates, static assets, media placeholder, and `requirements.txt`.
- `frontend/` contains the Vite application, source pages/components,
  `.env.example`, `package.json`, and the committed npm lockfile.
- `backend/config/settings.py` loads the backend `.env`, configures SQLite,
  CORS/CSRF, static/media paths, REST endpoints, and local/production cache
  behavior.
- Root `.gitignore` excludes local environment files, virtual environments,
  `node_modules`, SQLite databases, and generated build output.
- GitHub Actions installs backend/frontend dependencies and runs Django checks,
  migration drift checks, backend tests, and the frontend production build.

## Clone and run

Use the complete PowerShell instructions in [README.md](../README.md) or
[TEAMMATE_SETUP.md](TEAMMATE_SETUP.md). Python 3.14.x and Node.js 24.x are the
documented versions. The local backend uses `backend/.env.example`; the Vite
client uses `frontend/.env.example`. The database defaults to a local
`backend/db.sqlite3`; a database file is not required from another developer.

## Verification

The following checks passed in this verification:

- Fresh local clone: requirements installed, `.env.example` copied, Django
  checks and migration drift checks passed, and all migrations applied to a
  newly created SQLite database.
- Fresh local clone: `npm ci` and `npm run build` passed.
- Fresh local clone: Django and Vite development servers started; the backend
  health endpoint and frontend root page each returned HTTP 200.
- Working tree: Django system check and migration drift check passed.

The GitHub Actions workflow is configured but was not run on GitHub in this
task because no commit or push was made.
