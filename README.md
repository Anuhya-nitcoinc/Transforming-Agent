# AI-Powered Autonomous File Transformation Platform

Phase 1 is the foundation layer for an autonomous file transformation platform. It provides the production scaffold, async API runtime, PostgreSQL schema, Celery wiring, Redis health checks, structured logging, and tests. It does not include file parsing, AI logic, mapping inference, or transformation execution logic yet.

## Stack

- Python 3.11+
- FastAPI async API
- SQLAlchemy 2 async ORM with asyncpg
- Alembic migrations
- Supabase cloud PostgreSQL via `DATABASE_URL`
- Celery 5 with Upstash Redis broker/result backend
- Pydantic v2 settings and schemas
- pytest and httpx

## Cloud Services

This project is configured for existing cloud services:

- PostgreSQL is Supabase cloud. Do not create a local database and do not run `CREATE DATABASE`.
- Redis is Upstash cloud. Do not start a local Redis container unless you intentionally replace the environment URLs.
- `docker-compose.yml` starts only the FastAPI app and Celery worker. It does not define Postgres or Redis services.

## Setup

Create and activate a virtual environment, then install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Keep real secrets only in `.env`. Use `.env.example` as a safe template.

## Alembic Migrations

Run migrations against the existing Supabase database:

```powershell
alembic upgrade head
```

This creates:

- `integrations`
- `target_templates`
- `mapping_repository`
- `transformation_executions`
- `transformation_logs`
- `dead_letter_queue`

## Run API Locally

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health endpoints:

```powershell
curl http://127.0.0.1:8000/api/v1/health
curl http://127.0.0.1:8000/api/v1/health/db
curl http://127.0.0.1:8000/api/v1/health/redis
curl http://127.0.0.1:8000/api/v1/health/celery
```

## Run Celery Worker

```powershell
celery -A app.celery_app.celery_app worker --loglevel=info --queues=default,csv_processing,xml_processing,json_processing,edi_processing,db_processing,manual_review,dead_letter
```

## Docker Compose

The compose file uses your `.env` values for Supabase and Upstash:

```powershell
docker-compose up --build
```

Then test:

```powershell
curl http://localhost:8000/api/v1/health
```

## Tests

Tests use the configured environment. The DB and Redis health tests require reachable Supabase and Upstash URLs:

```powershell
pytest tests/
```

## Logging

Logs are JSON formatted and include:

- `timestamp`
- `level`
- `service`
- `logger`
- `correlation_id`
- `message`

The API middleware accepts `x-correlation-id` or generates one automatically.
