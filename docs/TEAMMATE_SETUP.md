# Teammate Setup

The following setup uses Windows PowerShell and a local SQLite database.

## 1. Clone and open the repository

```powershell
git clone https://github.com/Obulesh37/BusTripAlert_Project.git
Set-Location BusTripAlert_Project
```

## 2. Configure the backend

```powershell
Set-Location backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set a unique `SECRET_KEY` in `.env`. Generate a local value with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

SQLite is the default development database. Do not commit `.env`, `.venv`, or `db.sqlite3`.

Initialize and validate:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py validate_geography_data
python manage.py import_geography_data
python manage.py validate_route_data
python manage.py import_route_data
```

Create an administrator:

```powershell
python manage.py createsuperuser
```

Start the backend:

```powershell
python manage.py runserver 127.0.0.1:8000
```

- Backend: `http://127.0.0.1:8000`
- Django admin: `http://127.0.0.1:8000/admin/`
- API health: `http://127.0.0.1:8000/api/v1/health/`

## 3. Configure and start the frontend

Open a second PowerShell window:

```powershell
Set-Location <path-to>\BusTripAlert_Project\frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

The Vite URL is normally `http://127.0.0.1:5173/`.

## 4. Run tests and builds

Backend:

```powershell
Set-Location backend
python manage.py test
```

Frontend:

```powershell
Set-Location frontend
npm run build
```

## Shared datasets and local data

Geography and route import commands read committed JSON/CSV files under `backend/data/`. Re-running imports is safe and does not replace administrator verification decisions.

SQLite databases and user accounts are local and are not synchronized through GitHub. Each teammate creates their own database and superuser. Demo and seed commands create explicitly unverified, unapproved development records.
