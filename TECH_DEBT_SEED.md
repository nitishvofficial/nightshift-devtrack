# DevTrack Technical Debt Seed (`TECH_DEBT_SEED.md`)

Target application for the **NightShift** hackathon project **DEBTZERO** (scanned by SonarQube and later improved by autonomous agents).

No intentional bugs, failing tests, or security vulnerabilities were introduced. Below are legitimate, incremental maintainability improvements suitable for a growing FastAPI + SQLAlchemy + SQLite codebase.

## 1. Architecture & Separation of Concerns
- **Service layer** (`Medium`): Introduce a thin `app/services.py` layer between FastAPI route handlers and SQLAlchemy CRUD operations so business rules (e.g. status transition checks, summary logic) are decoupled from HTTP transport and persistence.
- **Domain routers** (`Low`): Move task and summary endpoints into `app/routers/tasks.py` and `app/routers/summary.py` as the API grows.
- **SQL-level aggregation** (`Medium`): Replace in-memory Python loops in `crud.get_project_summary` with SQL `GROUP BY` queries for better scalability on large task tables.

## 2. Configuration & Environment Handling
- **Typed settings class** (`Medium`): Replace direct `os.getenv("DATABASE_URL", ...)` reads with a `pydantic-settings` `Settings` class covering database URL, app metadata, and CORS configuration.
- **Consistent schema inheritance** (`Low`): Refactor `TaskUpdate` to inherit directly from `BaseModel` rather than `TaskBase` to avoid redundant field overrides.

## 3. Observability & Error Handling
- **Structured logging** (`Medium`): Add structured request and domain event logging (task creation, updates, deletion, assignment).
- **Unified error envelope** (`Low`): Add custom exception handlers for `HTTPException` and `SQLAlchemyError` returning a consistent JSON error schema.
- **Database rollback handling** (`Medium`): Wrap commit operations in explicit rollback-on-error helpers to handle integrity or operational errors cleanly.

## 4. Data Model & Migrations
- **Database migrations** (`High`): Replace `Base.metadata.create_all(bind=engine)` in the FastAPI lifespan hook with Alembic migrations for safe, versioned schema evolution.
- **Normalized entities** (`Medium`): Extract `developers` and `projects` into dedicated tables with foreign keys instead of free-text `assignee` and `project` columns.
- **Composite indexes** (`Low`): Add composite indexes for common filter combinations such as `(project, status)` and `(assignee, status)`.

## 5. API & Pagination
- **Pagination and sorting** (`Medium`): Add `limit`, `offset`, and `sort_by` query parameters (plus total count metadata) to `GET /tasks`.
- **API versioning** (`Low`): Prefix endpoints with `/api/v1` before external clients integrate.

## 6. Testing & Quality Gates
- **Static analysis config** (`Medium`): Add `pyproject.toml` configuration for Ruff, mypy, and SonarQube (`sonar-project.properties`).
- **Coverage & edge-case tests** (`Low`): Add pytest coverage thresholds (`pytest-cov`) and boundary tests for max string lengths, empty summaries, and whitespace-only assignees.
