# Stage 2 - Authentication and Role Management

**Status: COMPLETED for the implemented application workflows and automated
verification.**

## Implemented behavior

- Email-based user accounts with Django password hashing and password
  validation.
- Public registration creates passenger accounts; operator registration
  creates a pending operator profile. Operator approval, rejection, and
  suspension are administrator-controlled.
- JWT access and refresh tokens support rotation and blacklist-based logout.
  Session login/logout and password reset/change flows are also available.
- The React client keeps access tokens in memory and uses an HttpOnly refresh
  cookie with CSRF protection.
- Backend permissions and frontend protected routes separate passenger,
  operator, admin, and internal demo access. Operator profile, bus, fleet, and
  journey APIs scope records to their owner.
- Expired, invalid, tampered, blacklisted, and cross-user refresh tokens are
  rejected. Cookie login, refresh, and logout do not depend on a stale bearer
  access token.

## Main endpoints and pages

- Accounts API: `/api/v1/accounts/register/`,
  `/api/v1/accounts/register/operator/`, `/api/v1/accounts/login/`,
  `/api/v1/accounts/token/`, `/api/v1/accounts/token/refresh/`,
  `/api/v1/accounts/logout/`, and `/api/v1/accounts/profile/`.
- Operator approval API: `/api/v1/operators/profiles/` and its
  `approve/` and `reject/` actions.
- Frontend: `/login`, `/register`, `/register/operator`, role-specific
  dashboards, and protected `/profile`.

## Verification

The full backend suite passed: 160 tests, with one PostgreSQL-only schedule
concurrency test skipped on SQLite. The suite includes registration and role
checks, operator approval/ownership tests, API login/logout, token rotation
and revocation, expired/invalid token handling, and cross-user refresh-token
isolation. The frontend production build passed. An authenticated browser
smoke test was not performed in this verification.
