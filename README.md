# Job Application Tracker API

A REST API to track job applications, interview rounds, and reminders during a job search. Built as a portfolio project to learn and demonstrate modern Python backend engineering.

> **Live demo:** `<add Railway/Fly.io URL after deployment>` · Interactive docs at `/docs`.

## Why this project

I built this to track my own job applications during my Python backend job search in Germany. Most spreadsheets get unwieldy after 30+ applications and don't capture the sequence of interview rounds well. This API is the data layer behind a personal dashboard.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Web framework | **FastAPI** | Async-native, automatic OpenAPI docs, modern Python types |
| ORM | **SQLAlchemy 2.x async** | Industry standard; async matches FastAPI's runtime |
| Database | **PostgreSQL 16** | Real DB (not SQLite) so behavior matches production |
| Migrations | **Alembic** | Schema evolution, with autogenerate from ORM |
| Validation | **Pydantic v2** | Fast, type-safe request/response models |
| Auth | **JWT (access + refresh)** | Stateless, standard for SPAs/mobile clients |
| Tooling | **uv + Ruff + pytest** | Fast modern tooling — uv for env/deps, Ruff for lint+format |
| Container | **Docker (multi-stage)** | Reproducible runtime, ~150 MB final image |
| CI | **GitHub Actions** | Lint + tests on every push, against real Postgres service |

## Architecture

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│   Client    │──HTTP─│   FastAPI   │──asyncpg──│ PostgreSQL  │
│ (Swagger UI │       │   routers   │       │             │
│  or curl)   │       │   + deps    │       │             │
└─────────────┘       └──────┬──────┘       └─────────────┘
                             │
                      ┌──────┴──────┐
                      │ CRUD layer  │
                      │ (SQLAlchemy │
                      │   async)    │
                      └─────────────┘
```

Layered design: `routers → crud → models`. Routers stay thin (HTTP concerns + validation), CRUD functions are unit-testable, models are SQLAlchemy ORM mapped to Pydantic schemas at the boundary.

Multi-tenant isolation: every query is scoped by `current_user.id` via the `get_current_user` FastAPI dependency. A user can never read or modify another user's data; cross-tenant access returns `404` (not `403`) so existence isn't leaked.

## Domain model

5 entities, owned by `User`:

- **Company** — companies you've applied to
- **Application** — a specific role at a company; status enum (applied → screening → interview → offer / rejected / withdrawn)
- **Interview** — one round per row, linked to an application; format + outcome enums
- **Reminder** — due date + message per application (e.g. "send thank-you note")

## Local setup

Prerequisites: **Python 3.12+**, **Docker**, [**uv**](https://github.com/astral-sh/uv) (`curl -LsSf https://astral.sh/uv/install.sh | sh`).

```bash
# 1. Install dependencies
uv sync

# 2. Start Postgres (in background)
docker compose up -d postgres

# 3. Apply migrations
uv run alembic upgrade head

# 4. Seed realistic demo data (optional but recommended for exploring)
uv run python -m scripts.seed

# 5. Run the API
uv run uvicorn app.main:app --reload

# 6. Open Swagger UI
open http://localhost:8000/docs
```

Or run everything with one command:

```bash
docker compose up --build
```

## Demo data & local exploration

The `scripts/seed.py` helper populates the DB with a realistic job-search state so `/docs` and the stats dashboard are worth clicking around.

**Creates:** `demo@example.com` / `password123` plus 4 companies, 12 applications (mixed statuses), 3 interviews, 3 reminders. Idempotent — safe to re-run.

```bash
uv run python -m scripts.seed
```

**Try in Swagger UI** (http://localhost:8000/docs):
1. `POST /auth/login` with `{"email":"demo@example.com","password":"password123"}` → copy the `access_token`.
2. Click the top-right **Authorize** button, paste `Bearer <token>`.
3. `GET /stats/dashboard` — response rate, interview rate, status breakdown.
4. `GET /applications?status=offer` — filter by status.
5. `GET /applications/{id}/timeline` — one application with its interviews and reminders.

See `../HOW_TO_TEST.md` at the workspace root for more walkthrough examples and troubleshooting.

## Tests

```bash
# Make sure a test DB exists (one-time):
docker exec jobtracker-postgres psql -U postgres -c 'CREATE DATABASE jobtracker_test;'

uv run pytest -v
```

Tests run against a real Postgres (per-test transaction rollback for isolation). **29 tests, all passing** — cover auth, CRUD on all 5 entities, multi-tenancy, the application timeline aggregate, and the dashboard stats query.

## API tour

```bash
# Register and log in
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"password123"}'

TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"password123"}' | jq -r .access_token)

# Create a company and an application
COMPANY_ID=$(curl -s -X POST http://localhost:8000/companies \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"Acme GmbH","location":"Berlin"}' | jq -r .id)

curl -X POST http://localhost:8000/applications \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d "{\"company_id\":$COMPANY_ID,\"role_title\":\"Junior Python Backend Developer\",\"applied_date\":\"2026-04-15\",\"source\":\"LinkedIn\"}"

# Get dashboard stats
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/stats/dashboard
```

## Design choices worth defending

- **Async SQLAlchemy** instead of sync — matches FastAPI's runtime, future-proofs for high concurrency.
- **CRUD layer separated from routers** — routers stay readable, CRUD is unit-testable in isolation.
- **Two queries for `/stats/dashboard`** instead of one over-clever `GROUP BY` with aggregates — easier to read, both queries are O(rows-for-user) with the existing index.
- **404 on cross-tenant access** instead of 403 — avoids leaking which IDs exist for other users.
- **Separate JWT secrets** for access vs refresh tokens — a leaked access secret can't mint refresh tokens.
- **Function-scoped test transactions** — fast tests against real Postgres, no SQLite divergence.
- **Multi-stage Dockerfile** — ~150 MB runtime image vs ~1 GB if naively built.

## What I would build next

- Refresh token rotation with server-side revocation list (currently stateless).
- Background job (Arq or APScheduler) to fire reminder emails when `due_date` passes.
- React/Next.js frontend that consumes this API.
- Rate limiting via `slowapi`.
- Structured logging with request IDs.

## Repo layout

```
app/
├── main.py             FastAPI app + router includes
├── config.py           Pydantic Settings (env-driven)
├── database.py         Async engine + session factory
├── deps.py             get_db, get_current_user
├── security.py         bcrypt + JWT
├── models/             SQLAlchemy ORM
├── schemas/            Pydantic Create/Update/Read variants
├── crud/               Thin DB query functions
└── routers/            HTTP routes
alembic/                Migrations
tests/                  27 pytest tests against real Postgres
```

---

Built by [Nafisa Islam](https://www.linkedin.com/in/nafisaislamtuc/) · M.Sc. Web Engineering, TU Chemnitz · Open to Junior Python Backend roles in Germany.
