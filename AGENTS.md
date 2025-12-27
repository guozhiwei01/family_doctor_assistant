# AGENTS

This repository uses a layered FastAPI architecture.
- API routes live in backend/app/api/v1
- Business logic in backend/app/services
- Data access in backend/app/repositories
- ORM models in backend/app/models/orm
- Pydantic schemas in backend/app/models/schema
- Core config/database/exceptions in backend/app/core

Keep new features aligned with this structure.
