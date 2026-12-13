# BusTripAlert

**Smart Bus Boarding Alert System**

BusTripAlert is a Django and SQLite web platform under development for passengers, bus operators, and platform administrators. The current implementation provides the complete authentication foundation, role-based dashboards, account administration, and session-based REST APIs.

**Current project stage:** Authentication and role-management foundation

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

The versioned API is mounted under `/api/v1/`. Existing unversioned API routes remain available for compatibility.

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
- Operators
- Buses
- Routes
- Bookings
- Live tracking
- Notifications
- Payments
- Support
- Admin panel
- Demo

Bus search, booking, GPS, payment, notification, and support behavior is not yet implemented.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django |
| REST API | Django REST Framework |
| Database | SQLite |
| Frontend | React, Vite, Axios, React Router |
| Icons | Bootstrap Icons |
| Authentication | Django sessions and custom email user model |
| Configuration | Python DotEnv |
| Cache | Django LocMemCache |
| Testing | Django TestCase |

---

## Project Structure

```text
BusTripAlert/
|-- backend/                Django REST API and server-rendered pages
|   |-- config/             Django project configuration
|   |-- apps/
|   |   |-- accounts/       Authentication, roles, dashboards, and APIs
|   |   |-- passengers/     Future passenger features
|   |   |-- operators/      Future operator features
|   |   |-- buses/          Future fleet management
|   |   |-- routes/         Future routes and schedules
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

The main implemented table is `accounts_user`, which stores:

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
- HTTP-only session cookies
- SameSite cookie policy
- Secure production cookies
- HTTPS redirect in production
- Public registration privilege-escalation prevention
- Profile fields restricted to name and phone number

---

## Quick Start

### 1. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r backend\requirements.txt
```

### 3. Configure environment

Copy `backend\.env.example` to `backend\.env`, then set the security values:

```text
SECRET_KEY=replace-with-a-strong-secret-key
DEBUG=True
```

### 4. Run migrations

```powershell
cd backend
python manage.py makemigrations
python manage.py migrate
```

### 5. Create an administrator

```powershell
python manage.py createsuperuser
```

### 6. Start the server

```powershell
python manage.py runserver
```

Open:
```text
http://127.0.0.1:8000/
```

### 7. Start the frontend

In a separate terminal:

```powershell
cd frontend
npm install
npm run dev
```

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
| `/dashboard/admin/` | Admin dashboard |
| `/dashboard/admin/users/` | User management |
| `/dashboard/admin/operators/` | Operator directory |
| `/dashboard/admin/users/create/` | Create user or operator accounts |
| `/admin/` | Django administration |
| `/api/v1/health/` | Versioned backend health and SQLite connectivity check |
| `/api/v1/accounts/` | Versioned accounts REST API |
| `/api/v1/operators/` | Versioned operator profile and approval REST API |
| `/api/v1/demo/` | Protected internal demo REST API |

---

## Running Tests

Run Django system checks:

```powershell
cd backend
python manage.py check
```

Run account and authorization tests:

```powershell
python manage.py test apps.accounts -v 2
```

