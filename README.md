# BusTripAlert

BusTripAlert is a full-stack Django REST Framework and React application. This implementation covers Stage 1 (project setup and backend/frontend connectivity) and Stage 2 (authentication and role management).

## Technology stack

- Backend: Python, Django, Django REST Framework, Simple JWT, SQLite, python-dotenv, django-cors-headers
- Frontend: React, Vite, JavaScript, React Router, Axios, Bootstrap 5

## Folder structure

```text
BusTripAlert_Project/
  backend/
    apps/
      accounts/
      core/
    config/
    media/
    static/
    manage.py
    requirements.txt
    .env.example
  frontend/
    src/
      components/
      context/
      layouts/
      pages/
      routes/
      services/
      styles/
    package.json
    .env.example
  README.md
```

## Backend setup

```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
..\.venv\Scripts\python.exe manage.py makemigrations
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

SQLite uses `backend/db.sqlite3` by default.

## Frontend setup

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev -- --host 127.0.0.1
```

The frontend development server normally runs at `http://127.0.0.1:5173`.

## Environment variables

Backend:

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `CORS_ALLOWED_ORIGINS`
- `JWT_ACCESS_MINUTES`
- `JWT_REFRESH_DAYS`

Frontend:

- `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1`

## API endpoints

### Public

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health/` | Backend health check |
| POST | `/api/v1/auth/register/` | Customer registration |
| POST | `/api/v1/auth/operator/register/` | Operator registration |
| POST | `/api/v1/auth/login/` | Email/password login |
| POST | `/api/v1/auth/token/refresh/` | Refresh access token |

### Authenticated

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/auth/me/` | Current user |
| POST | `/api/v1/auth/logout/` | Blacklist refresh token |
| GET | `/api/v1/auth/demo/` | Internal demo area |

### Administrator

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/auth/users/` | List users |
| GET | `/api/v1/auth/operators/` | List operators |
| GET | `/api/v1/auth/operators/pending/` | List pending operators |
| GET | `/api/v1/auth/operators/<id>/` | Operator detail |
| POST | `/api/v1/auth/operators/<id>/approve/` | Approve operator |
| POST | `/api/v1/auth/operators/<id>/reject/` | Reject operator |
| POST | `/api/v1/auth/operators/<id>/activation/` | Activate/deactivate operator |

## Roles

- Customer: standard customer dashboard and own account access.
- Operator: must be approved before operator dashboard access.
- Admin: manage users and operator approval/activation.
- Internal Demo User: restricted demo-area access.

## Authentication workflow

1. Customer or operator registers.
2. Login uses email and password.
3. Simple JWT returns access and refresh tokens.
4. Axios adds the access token to API requests.
5. Axios refreshes an expired access token when a refresh token exists.
6. Logout blacklists the refresh token.
7. Protected React routes and Django permissions enforce role restrictions.

## Tests

```powershell
..\.venv\Scripts\python.exe backend/manage.py test apps.accounts apps.core
```

Frontend:

```powershell
cd frontend
npm run build
```

## Verification

- Backend migrations and Django system checks completed.
- Targeted Django tests passed: 5 tests.
- Frontend production build completed successfully.
- Health endpoint, CORS, customer registration, login, protected user endpoint, and logout were verified through HTTP.



<!--  don't remove this  -->
### Admin details
http://127.0.0.1:8000/admin/

email : bus@gmail.com
password : bus@123
