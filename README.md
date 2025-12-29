# Kidney Care Assistant

FastAPI-based assistant with a clean layered architecture (API, services, repositories, models) and multi-provider LLM support.

## Structure
- backend/app/main.py: FastAPI entrypoint
- backend/app/api/v1: API routes
- backend/app/services: business logic
- backend/app/repositories: data access
- backend/app/models/orm: SQLModel ORM entities
- backend/app/models/schema: Pydantic schemas
- backend/app/core: config/database/exceptions

## Setup
1) python -m venv .venv
2) .\.venv\Scripts\activate
3) pip install -r backend\requirements.txt

## Run
uvicorn backend.app.main:app --reload

## Environment
Copy .env.example (if present) to .env and adjust.

## Database
Set `DATABASE_URL` to a Postgres DSN (example: `postgresql+psycopg://postgres:postgres@localhost:5432/kidney_care`).

## Tests
No tests included currently.
