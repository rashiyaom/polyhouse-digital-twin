# Backend Platform (`backend/`)

Application API and asynchronous job orchestration layer (Phase 08).

## Responsibilities
- `app/api/v1/`: Versioned REST endpoints for case submission, simulation status, diagnostics, and result downloads.
- `app/services/`: Business logic bridging HTTP schemas and `polyhouse` engine public interfaces.
- `app/schemas/`: API request/response DTOs aligned with `contracts/*.schema.json`.
- `app/jobs/` & `app/workers/`: Asynchronous simulation queue and worker execution wrappers.
- `app/repositories/`: Metadata persistence for simulation runs, user designs, and comparison sets.
- `app/middleware/` & `app/config/`: Authentication, CORS, logging, and runtime settings.

## Architectural Boundary
`backend/` consumes `engine/` exclusively via public interfaces and `contracts/`. Physics equations and numerical discretization MUST NOT live in `backend/`.

## Provisional Stack (Uninstalled)
FastAPI + Pydantic v2 + background worker queue (Celery/RQ/ARQ TBD in Phase 08).
