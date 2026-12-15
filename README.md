# AI Asset Health Prediction

AI Asset Health Prediction is a full-stack application that helps facilities teams monitor
physical equipment and maintain it before failures happen. The system combines simulated
or uploaded sensor readings with a trained failure model, then presents health scores,
risks, alerts, maintenance history, and work orders in a React dashboard.

Supported assets include chillers, pumps, generators, AHUs, and elevators.

## What the application does

- Registers physical assets and stores their location, manufacturer, model, serial number,
  installation date, and maintenance history.
- Accepts temperature, vibration, pressure, power draw, runtime hours, and timestamps.
- Accepts sensor readings one at a time, in batches, or as CSV uploads.
- Rejects impossible values and duplicate asset/timestamp readings.
- Builds 20 rolling sensor features with the existing `ml/features.py` module.
- Uses the existing Random Forest model to estimate failure within 7 days.
- Converts failure probability into a health score:
  - `Good`: 75–100
  - `Watch`: 50–74
  - `Critical`: 0–49
- Uses SHAP to identify the top three reasons behind an elevated risk.
- Estimates remaining useful life only for Watch/Critical assets.
- Marks old or missing data as stale or insufficient; it does not claim an unknown asset is healthy.
- Creates grouped alerts and optional work orders for high-risk assets.
- Allows maintenance managers to assign work and technicians to complete it.
- Writes completed work to an asset's maintenance history.
- Uses Gemini for maintenance recommendations when an API key is available.
- Falls back to a local template recommendation if Gemini is unavailable or has no key.

## Architecture

```text
React / Vite frontend
        |
        | HTTP with JWT bearer token
        v
FastAPI routers
        |
        +--> Authentication and role enforcement
        +--> Asset and maintenance services
        +--> Sensor ingestion and validation
        +--> Scoring, SHAP, and RUL service
        +--> Alert and work-order services
        +--> Gemini/template recommendation service
        |
        v
SQLAlchemy database
        |
        +--> SQLite for local use
        +--> PostgreSQL through Docker Compose
```

## Project structure

```text
app/
  main.py                 FastAPI app, middleware, and error handlers
  config.py               Environment-based configuration
  database.py             SQLAlchemy engine and database sessions
  security.py             Password hashing, JWT, and role checks
  models/tables.py        Users, assets, readings, snapshots, alerts, work orders
  schemas/                Pydantic input/output models
  routers/                REST endpoint modules
  services/               Scoring, alert, and recommendation logic

frontend/
  src/App.tsx             Login and dashboard screens
  src/api.ts              Axios client and frontend types
  src/style.css           Responsive application styles
  vite.config.ts          Vite proxy to FastAPI

ml/
  simulator.py            Existing demo sensor simulator
  features.py             Existing 20-feature calculation

models/
  failure_model.joblib    Existing Random Forest failure model
  rul_model.joblib        Existing rough remaining-life model
  model_metadata.json     Exact model feature order and threshold

alembic/                  Database migration files
scripts/seed.py           Demo users, assets, readings, alerts, work orders, and history
tests/                    pytest test suite
start.bat                 Windows launcher and Gemini key prompt
```

## Requirements

- Windows 10 or 11
- Python 3.13
- Node.js 22 or newer
- npm
- Optional: Docker Desktop for PostgreSQL

The Python requirements keep `scikit-learn==1.6.1`, matching the included models.

## Quick start with start.bat

From the project root:

```powershell
start.bat
```

The launcher performs these steps:

1. Creates `venv` if it does not exist.
2. Installs Python dependencies.
3. Prompts for a Gemini API key.
4. Stores the key in the local `.env` file when provided.
5. Keeps an existing `.env` key if Enter is pressed.
6. Creates or migrates `asset_health.db` on a first run.
7. Seeds demo data only when the SQLite database is first created.
8. Starts FastAPI on port 8000.
9. Starts Vite on port 5173.
10. Opens the frontend in the browser.

Press Enter at the Gemini prompt to use the template fallback instead of an external API.

The `.env` file is ignored by Git and should not be committed.

## Demo login accounts

After seeding:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `admin123` |
| Maintenance Manager | `manager@example.com` | `manager123` |
| Technician | `tech@example.com` | `tech123` |

The demo seed replaces existing demo data and creates 24 assets with approximately 180 days
of hourly sensor readings.

## Manual startup

### Backend

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
venv\Scripts\alembic.exe upgrade head
venv\Scripts\python.exe scripts\seed.py
venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Application addresses:

- Frontend: `http://127.0.0.1:5173`
- API: `http://127.0.0.1:8000`
- Swagger documentation: `http://127.0.0.1:8000/docs`
- Health endpoint: `http://127.0.0.1:8000/health`

Vite proxies `/api` requests to FastAPI.

## Environment variables

Copy `.env.example` to `.env` and edit it:

| Variable | Purpose | Default |
|---|---|---|
| `APP_NAME` | FastAPI application title | `AI Asset Health Prediction` |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./asset_health.db` |
| `JWT_SECRET` | Secret used to sign JWT tokens | Development fallback |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_MINUTES` | Login-token lifetime | `60` |
| `STALE_READING_HOURS` | Age after which a reading is stale | `24` |
| `LLM_API_KEY` | Gemini API key | Empty |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.5-flash` |

Replace `JWT_SECRET` and `LLM_API_KEY` before deployment. The seed passwords are demo-only.

## Database modes

### SQLite

The default is SQLite:

```dotenv
DATABASE_URL=sqlite:///./asset_health.db
```

No Docker database is required. This is the simplest mode for local development.

### PostgreSQL with Docker

Set a PostgreSQL URL in `.env`:

```dotenv
DATABASE_URL=postgresql+psycopg2://asset_user:asset_password@localhost:5432/asset_health
```

Start the complete Docker environment:

```powershell
docker compose up --build
```

Docker Compose starts PostgreSQL and runs Alembic migrations and the seed script automatically.

## Database tables

| Table | Purpose |
|---|---|
| `users` | Accounts, password hashes, roles, active status |
| `assets` | Equipment register and installation details |
| `sensor_readings` | Time-series temperature, vibration, pressure, power, runtime |
| `health_snapshots` | Historical scores, bands, failure probability, RUL, SHAP reasons |
| `alerts` | Grouped open/closed asset alerts |
| `work_orders` | Assignment and completion status for maintenance tasks |
| `maintenance_history` | Permanent record of completed work |

Alembic migrations are stored in `alembic/versions/`.

## Roles and permissions

| Action | Admin | Maintenance Manager | Technician |
|---|---:|---:|---:|
| Login and view dashboard | Yes | Yes | Yes |
| Create/update/delete assets | Yes | No | No |
| Change user roles | Yes | No | No |
| Create/assign work orders | Yes | Yes | No |
| Complete assigned work | Yes | Yes | Yes |
| Close alerts | Yes | Yes | No |

Role checks run on the server, not only in the frontend.

## API overview

Protected endpoints expect:

```text
Authorization: Bearer <access-token>
```

Important endpoints:

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/signup`, `POST /auth/login`, `GET /auth/me` |
| Users | `GET /users`, `PATCH /users/{user_id}/role` |
| Assets | `POST /assets`, `GET /assets`, `PATCH /assets/{asset_id}`, `DELETE /assets/{asset_id}` |
| Maintenance | `GET /assets/{asset_id}/maintenance`, `POST /assets/{asset_id}/maintenance` |
| Readings | `POST /assets/{asset_id}/readings`, `POST /assets/{asset_id}/readings/batch`, `POST /assets/{asset_id}/readings/csv` |
| Scores | `POST /assets/{asset_id}/score`, `GET /assets/{asset_id}/score` |
| Recommendations | `GET /assets/{asset_id}/recommendation` |
| Alerts | `GET /alerts`, `POST /alerts/{alert_id}/close` |
| Work orders | `POST /work-orders`, `PATCH /work-orders/{id}/assign`, `POST /work-orders/{id}/complete` |
| Dashboard | `GET /dashboard`, `GET /dashboard/trend` |

Swagger at `/docs` provides request schemas and interactive testing.

## Scoring behavior

At least 72 valid hourly readings are required for a score. The system:

1. Loads readings from oldest to newest.
2. Checks whether the latest reading is stale.
3. Calls `ml/features.make_features`.
4. Uses the exact 20-feature order from `model_metadata.json`.
5. Calculates failure probability.
6. Calculates `health_score = round(100 * (1 - probability))`.
7. Stores a health snapshot.
8. Uses SHAP for the top three reasons.
9. Calls the RUL model only for Watch/Critical results.

Insufficient-data and stale responses contain no made-up health score or band.

The RUL model has approximately 537 hours of mean absolute error. This estimate should be
shown as rough guidance, not a precise failure deadline.

## Sensor validation

The API rejects:

- Negative vibration, pressure, or power draw.
- Negative chiller temperature.
- Values outside the defined physical ranges.
- Non-finite values such as NaN or infinity.
- Duplicate asset/timestamp combinations.
- CSV files without the required sensor columns.

## Alert behavior

Repeated occurrences of the same issue for the same asset update one open alert rather than
creating a duplicate. The alert:

- Increments `occurrence_count`
- Updates `last_seen`
- Keeps the original `first_seen`
- Updates its message

Critical health and high-severity sensor alerts can create open work orders automatically.

## Gemini recommendations

Set `LLM_API_KEY` through `start.bat`, `.env`, or the process environment. The default model
is `gemini-2.5-flash`.

Gemini failures, missing keys, API timeouts, invalid credentials, or empty responses fall back
to a safe template recommendation. The recommendation response includes `uses_template` so the
frontend or API consumer knows which source was used.

The API key is never returned by the recommendation endpoint or committed to Git.

## Sensor ingestion example

Single reading:

```json
{
  "timestamp": "2026-12-15T10:00:00Z",
  "temperature": 46,
  "vibration": 1.5,
  "pressure": 8,
  "power_draw": 120,
  "runtime_hours": 2400
}
```

CSV format:

```csv
timestamp,temperature,vibration,pressure,power_draw,runtime_hours
2026-12-15T10:00:00Z,46,1.5,8,120,2400
```

## Testing

Run backend tests:

```powershell
venv\Scripts\python.exe -m pytest -q
```

Run frontend production build:

```powershell
cd frontend
npm run build
```

Validate Docker Compose:

```powershell
docker compose config
```

## Production assumptions

Before a real deployment:

- Replace the JWT secret.
- Rotate all demo passwords.
- Add HTTPS and a reverse proxy.
- Restrict CORS origins.
- Store secrets in a managed secret store.
- Use PostgreSQL with backups.
- Run Alembic rather than relying on `create_all`.
- Add API rate limiting and login throttling.
- Monitor model and API errors.
- Configure authentication cookies or a secure token-storage policy.
- Keep sensor limits and alert rules configurable.
