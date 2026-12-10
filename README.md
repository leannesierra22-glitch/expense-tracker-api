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
