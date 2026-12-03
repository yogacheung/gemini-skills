---
name: enterprise-backend-api
description: Designs and hardens production backend APIs (FastAPI, Node.js, Go) with clean service layering, OAuth2/JWT and RBAC middleware, rate limiting, idempotency keys, OpenTelemetry structured logging, /healthz and /readyz probes, and non-root multi-stage Dockerfiles. Don't use for SQL schema migrations (use enterprise-db-architect) or Cloud Run/ADK CLI ops (use google-cloud-adk-ops).
---

# Enterprise Backend API Architect

Use this skill when building, reviewing, or hardening production HTTP/RPC backend services in Python (FastAPI), Node.js/TypeScript, or Go.

## Core Service Standards

1. **Clean Layering**:
   - Separate transport handlers (`routes/` or `handlers/`), request/response schemas (`schemas/`), domain business logic (`services/`), and persistence adapters (`repositories/`). Never mix SQL queries directly into HTTP controllers.
2. **Authentication & Authorization (OAuth2 / JWT + RBAC)**:
   - Verify JWT signature, `iss`, `aud`, and `exp` on every protected route via centralized middleware/dependencies.
   - Enforce RBAC/tenant checks at the service layer (deny by default).
   - Never combine wildcard CORS (`*`) with `credentials: true` / `allow_credentials=True`.
3. **Resilience & Idempotency**:
   - Apply per-IP / per-tenant rate limiting on public and write endpoints.
   - Require `Idempotency-Key` headers on non-idempotent `POST` mutations (billing, orders, job creation) backed by a unique constraint + TTL store.
   - Set explicit upstream HTTP/DB timeouts and bounded retries with jitter.
4. **Observability & Probes**:
   - Emit structured JSON logs with `request_id` / OpenTelemetry `trace_id` and `span_id` (redact secrets, tokens, and PII).
   - Expose lightweight `/healthz` (liveness, no external I/O) and `/readyz` (readiness, verifies DB/queue connectivity).
5. **Container Hardening**:
   - Use multi-stage Docker builds, pinned base images, and a non-root `USER` in the final stage.

See concrete FastAPI/Go/Docker templates in [references/api-security-and-ops.md](references/api-security-and-ops.md).

## Automated Readiness Audit

Run the bundled stdlib Python checker against any backend service directory:

```bash
python3 .agents/skills/enterprise-backend-api/scripts/check_api_readiness.py /path/to/backend
python3 .agents/skills/enterprise-backend-api/scripts/check_api_readiness.py /path/to/backend --json
```

Run `--help` to view all options. Resolve all `HIGH` findings (hardcoded secrets, wildcard CORS with credentials, root-user Dockerfiles) before deployment.
