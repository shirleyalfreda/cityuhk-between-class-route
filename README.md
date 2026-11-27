# CityUHK Between-Class Accessible Route Planner

DSC5003 Track 1 · Database Application Development

This project combines a supplied CityUHK class-meeting sample, documented teaching venues, and campus connections to help students estimate whether they can reach their next class on time. It compares standard walking routes and candidate step-free routes, then compares the estimated travel-time range with the break between classes. If the available evidence cannot establish a route, the application explains that the route could not be confirmed. Route results show the supporting evidence and the assumptions used to estimate travel time.

## Repository structure

| Directory | Contents |
| --- | --- |
| `frontend/` | React interface |
| `backend/` | FastAPI services and NetworkX routing and travel-time estimates |
| `database/` | PostgreSQL migrations, constraints, and example SQL queries |
| `data/` | Class meeting, venue, and route samples with a source register |
| `scripts/` | Data import, validation, and synthetic benchmark data generation |
| `tests/` | Routing, API, database, and end-to-end tests |
| `docs/` | API contract, ER diagram, architecture, and submission materials |

## Team workflow

Create a task branch from `main` and link the pull request to its issue. M1 reviews and integrates pull requests. Record the source, version or page number, and verification date in `data/sources.yaml`. Keep real samples and synthetic data separate. Keep account credentials, login sessions, and personal timetables out of the repository.

- November 24: Confirm data fields and API contracts.
- November 27: Verify the first end-to-end flow.
- November 30: Freeze features.
- December 4: Verify setup and execution from a clean environment.
- December 5: Internal submission target.
- December 6 at 23:59: Course submission deadline.

## Running the application

### Backend (M4, FastAPI)

Requires Python 3.9+. From the repository root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive OpenAPI UI. The service reads `data/*.csv` and `data/time_model.json`
at start-up; set `ROUTE_DATA_DIR` to point elsewhere and `ROUTE_DATA_SOURCE=postgres` + `ROUTE_POSTGRES_DSN` once M3's
schema is imported. Full contract: `docs/api.md`; algorithm notes: `backend/README.md`.

### Frontend (M5, React)

With the backend running, open another terminal from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The development server proxies `/api` to the backend. Frontend setup, source links and limitations are documented in `frontend/README.md`.

Run the test suite from the repository root:

```bash
.venv/bin/python -m pytest -q
```

### Database and M3 handover

M3's migration, importer, example queries, ER diagrams and benchmark records are available as normal files in `database/`, `scripts/`, `tests/` and `docs/m3/`. The original workbook remains at the repository root and the M2 inputs remain in `data/`. See `docs/m3/README.md` for setup and validation commands. The M4 service can read the same route data from CSV (default) or the imported PostgreSQL `cityu` schema.

### PostgreSQL-backed demonstration

For the database-backed demonstration, create a **new** local database and import the current repository data. These commands assume a local PostgreSQL role matching `$USER` and a Unix-domain socket; use your own DSN for a different setup. Run migrations once per new database:

```bash
.venv/bin/python -m pip install -r backend/requirements.txt -r database/requirements.txt
createdb cityuhk_demo
psql -X -v ON_ERROR_STOP=1 -d cityuhk_demo -f database/1.sql
psql -X -v ON_ERROR_STOP=1 -d cityuhk_demo -f database/2.sql
psql -X -v ON_ERROR_STOP=1 -d cityuhk_demo -f database/3.sql
PGDATABASE=cityuhk_demo PGUSER="$USER" .venv/bin/python scripts/写入数据脚本.py
```

Then start the same FastAPI service with PostgreSQL as its route-data source:

```bash
ROUTE_DATA_SOURCE=postgres \
ROUTE_POSTGRES_DSN=postgresql:///cityuhk_demo \
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

The React frontend still calls `/api/venues` and `/api/route`; no database credentials belong in the browser. Check `http://127.0.0.1:8000/api/health` for `loaded_from: postgres:cityu` and the imported counts. For the current data snapshot, expect 133 venues, 106 route nodes and 205 route edges. `CITYU_TEST_DATABASE_DSN=postgresql:///cityuhk_demo .venv/bin/python -m pytest -q tests/test_postgres_integration.py` checks all 30 demo cases against CSV mode. The service loads the database tables at startup, then performs venue search and NetworkX routing in memory; restart it after importing a new data snapshot. The time model and source register remain file-backed.

Course and schedule API endpoints have not yet been implemented. The workbook's meeting patterns and 30 cases are samples for testing, not verified personal timetables.
