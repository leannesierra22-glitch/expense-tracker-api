# Expense Tracker API

A personal finance REST API built with Flask for logging, filtering, updating, and deleting user-owned expenses.

## Setup

1. **Clone the repository and move into the project folder:**
   ```bash
   git clone https://github.com/leannesierra22-glitch/expense-tracker-api.git
   cd expense-tracker-api
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
   *(On Windows PowerShell: `.venv\Scripts\Activate.ps1`)*

3. **Install dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Run the Flask development server:**
   ```bash
   export FLASK_APP="expense_tracker_api:create_app"
   flask run --port 5050
   ```

## Environment variables

Create your local `.env` file from `.env.example` before starting the app (never commit `.env` to Git):

```bash
cp .env.example .env
```

- **`FLASK_ENV`**: Selects the active configuration (`development`, `testing`, or `production`).
- **`DATABASE_URL`**: Database connection string (defaults to `sqlite:///dev.db` in `instance/dev.db` for local development).
- **`JWT_SECRET`**: Required secret key used to sign and verify JWT authentication tokens (replace with a long random string in production).

## Migrations

Once SQLAlchemy models are defined (with `FLASK_APP="expense_tracker_api:create_app"` set and your virtual environment active), manage database schema changes using Flask-Migrate:

1. **Initialize the migrations folder (first time only, if `migrations/` does not exist yet):**
   ```bash
   flask db init
   ```

2. **Generate a new migration script after adding or updating models:**
   ```bash
   flask db migrate -m "Describe your schema change"
   ```

3. **Apply pending migrations to your database:**
   ```bash
   flask db upgrade
   ```

## Authentication & Profile Endpoints

Authentication uses stateless `HS256` JWT bearer tokens signed with `JWT_SECRET` and configured with `JWT_ACCESS_TOKEN_LIFETIME_SECONDS`.

| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | No | Validates `email` and `password`, hashes password with `scrypt`, and creates a `User` (`201 Created`). |
| `POST` | `/auth/login` | No | Verifies credentials via `check_password_hash` and returns a signed `Bearer` JWT (`sub`, `role`, `iat`, `exp`). |
| `GET` | `/auth/me` | Bearer JWT | Loads the caller via `g.user_id` and returns public profile fields (`id`, `email`, `role`, `created_at`). |
| `PATCH` | `/auth/me` | Bearer JWT | Updates the caller's `email` only (allow-list enforced; blocks `id`, `role`, `password_hash`, and `created_at`). |

## Authentication & Profile Endpoints

Authentication uses stateless `HS256` JWT bearer tokens signed with `JWT_SECRET` and configured with `JWT_ACCESS_TOKEN_LIFETIME_SECONDS`.

| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | No | Validates `email` and `password`, hashes password with `scrypt`, and creates a `User` (`201 Created`). |
| `POST` | `/auth/login` | No | Verifies credentials via `check_password_hash` and returns a signed `Bearer` JWT (`sub`, `role`, `iat`, `exp`). |
| `GET` | `/auth/me` | Bearer JWT | Loads the caller via `g.user_id` and returns public profile fields (`id`, `email`, `role`, `created_at`). |
| `PATCH` | `/auth/me` | Bearer JWT | Updates the caller's `email` only (allow-list enforced; blocks `id`, `role`, `password_hash`, and `created_at`). |

### Security & Auth Verification

- Passwords are stored exclusively as one-way Werkzeug `scrypt` hashes (`User.password_hash`); plaintext passwords are never persisted or returned in JSON responses.
- Invalid credentials on `POST /auth/login` (unknown email or wrong password) return a generic `401 Unauthorized` response (`{"code": "unauthorized", "message": "Invalid email or password", "fields": {}}`).
- Protected routes distinguish authentication failures (`401` for missing, expired, or invalid `Bearer` JWTs) from authorization failures (`403` for valid non-admin tokens on admin endpoints).

## Expense Endpoints

All `/api/expenses` routes require a valid `Bearer` JWT (`@token_required`).

- `POST /api/expenses` — Creates a new expense owned by `g.user_id` (`201 Created`, `400 validation_error`).
- `GET /api/expenses` — Lists all expenses belonging to `g.user_id` (`200 OK`).
- `GET /api/expenses/<id>` — Fetches a single expense by ID (`200 OK`, `404 not_found`).
- `PATCH /api/expenses/<id>` — Partially updates an expense (`200 OK`, `400 validation_error`, `404 not_found`).
- `DELETE /api/expenses/<id>` — Deletes an expense (`204 No Content`, `404 not_found`).

### Ownership Enforcement

- Single-expense endpoints (`GET`, `PATCH`, `DELETE /api/expenses/<id>`) filter by both `id` and `user_id=g.user_id`, returning a non-enumerating `404 Not Found` if an expense does not exist or belongs to another user.

## Expense Endpoints

All `/api/expenses` routes require a valid Bearer JWT (`@token_required`).

- `POST /api/expenses` — Creates a new expense owned by `g.user_id` (`201`, `400`).
- `GET /api/expenses` — Returns paginated expenses for `g.user_id` (`page` default `1`, `per_page` default `20`, max `50`).
- `GET /api/expenses/<id>` — Fetches one owned expense (`200`, non-enumerating `404`).
- `PATCH /api/expenses/<id>` — Partially updates one owned expense (`200`, `400`, `404`).
- `DELETE /api/expenses/<id>` — Deletes one owned expense (`204`, `404`).

## Docker Compose (App + PostgreSQL)

Run the entire API stack (`web` running Flask + Gunicorn and `db` running PostgreSQL 16) locally with one command.

### Prerequisites

- **Docker** and **Docker Compose** installed and running (no local Python virtual environment required when running via Compose).

### 1. Environment Setup

Copy `.env.example` to `.env` (`.env.example` is tracked in Git; `.env` is ignored and never committed):

```bash
cp .env.example .env
```

Update `.env` with your local development values:

- `JWT_SECRET` — Secret key used to sign and verify JWT tokens.
- `DATABASE_URL` — PostgreSQL connection string pointing to the Compose `db` service (`postgresql+psycopg://expense_user:change_me@db:5432/expense_tracker`).
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` — Credentials and database name used to initialize the `db` container (must match `DATABASE_URL`).

### 2. Start the Stack

Build and start both the `web` (Gunicorn + Flask API on port `8000`) and `db` (PostgreSQL 16) services:

```bash
docker compose up --build -d
```

### 3. Run Database Migrations

Once both containers are running and `db` is healthy, apply the Alembic migrations inside the `web` container:

```bash
docker compose exec -e FLASK_APP=expense_tracker_api:create_app web flask db upgrade
```

### 4. Verify It Works

1. **Health check (`200 OK`):**
   ```bash
   curl -i http://localhost:8000/api/health
   # Returns: {"status": "ok"}
   ```
2. **Register a user (`POST /auth/register`):**
   ```bash
   curl -X POST http://localhost:8000/auth/register \
     -H "Content-Type: application/json" \
     -d '{"email": "compose_test@example.com", "password": "ComposePass123!"}'
   ```
3. **Log in and copy `access_token` (`POST /auth/login`):**
   ```bash
   curl -X POST http://localhost:8000/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email": "compose_test@example.com", "password": "ComposePass123!"}'
   ```
4. **Create an expense (`POST /api/expenses`):**
   ```bash
   curl -X POST http://localhost:8000/api/expenses \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer <access_token>" \
     -d '{
       "title": "Compose test expense",
       "amount": 12.34,
       "category": "testing",
       "spent_on": "2026-12-20",
       "notes": "Created via docker compose environment"
     }'
   ```

### 5. Shutdown & Persistence Check

PostgreSQL stores all database files in the named volume `expense_db_data` (`/var/lib/postgresql/data`), so your records survive container restarts:

1. **Stop and remove containers:** `docker compose down`
2. **Start the stack again:** `docker compose up -d`
3. **Verify saved data persists:** Log in (`POST /auth/login`) and call `GET http://localhost:8000/api/expenses` with `Authorization: Bearer <access_token>`—your `"Compose test expense"` record is still returned.

## Production Deployment (Render + Neon)

- **Live Base URL:** `https://onrender.com`
- **Container Image:** `ghcr.io/leannesierra22-glitch/expense-tracker-api:latest` (`linux/amd64`)
- **Database:** Managed PostgreSQL 16 on Neon (`?sslmode=require`)
- **Container Startup Command:** `flask db upgrade && gunicorn --bind 0.0.0.0:$PORT "expense_tracker_api:create_app()"`
- **Health Check Endpoint:** `GET https://onrender.com` → `200 OK` (`{"status": "ok"}`)
