# CityUHK Between-Class Accessible Route Planner

DSC5003 Track 1 · Database Application Development

This project combines publicly available CityUHK class meetings, teaching venues, and documented campus connections to help students estimate whether they can reach their next class on time. It compares standard walking routes and candidate step-free routes, then compares the estimated travel-time range with the break between classes. If the available evidence cannot establish a route, the application explains that the route could not be confirmed. Route results show the supporting evidence and the assumptions used to estimate travel time.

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
python -m venv .venv
.venv\Scripts\activate            # Windows (PowerShell); use `source .venv/bin/activate` on macOS/Linux
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive OpenAPI UI. The service reads `data/*.csv` and `data/time_model.json`
at start-up; set `ROUTE_DATA_DIR` to point elsewhere and `ROUTE_DATA_SOURCE=postgres` + `ROUTE_POSTGRES_DSN` once M3's
schema is imported. Full contract: `docs/api.md`; algorithm notes: `backend/README.md`.

Run the test suite from the repository root:

```bash
pytest
```

### Frontend, database and scripts

Setup, data import, test, and demo commands will be documented here once the services are integrated.
