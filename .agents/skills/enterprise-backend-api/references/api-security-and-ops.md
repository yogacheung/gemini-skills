# Backend API Security & Operations Reference

Production templates for service layering, auth/RBAC, idempotency, observability, and non-root containers.

## 1. Recommended Service Layout

```text
service/
├── app/
│   ├── main.py              # App wiring, CORS, OpenTelemetry, /healthz, /readyz
│   ├── config.py            # Typed settings loaded from environment/Secret Manager
│   ├── middleware/          # Request ID, rate limit, JWT/RBAC dependency
│   ├── routes/              # Thin HTTP controllers + OpenAPI schemas
│   ├── services/            # Domain logic + idempotency + authorization checks
│   └── repositories/        # Data-access interfaces and implementations
├── tests/                   # Unit + contract + authz negative tests
└── Dockerfile               # Multi-stage non-root image
```

## 2. Health vs. Readiness Probes

| Probe | Path | Purpose | External Dependencies |
| :--- | :--- | :--- | :--- |
| **Liveness** | `GET /healthz` | Confirms process event loop is alive | **None** (never query DB here) |
| **Readiness** | `GET /readyz` | Confirms pod can accept traffic | Lightweight DB `SELECT 1` + cache ping with short timeout (`<= 2s`) |

## 3. CORS & Auth Hardening Rules

- Specify an explicit allowlist of origins (`["https://app.example.com"]`) whenever cookies or `Authorization` headers are allowed.
- Reject `alg: none` and enforce explicit allowed JWT algorithms (`RS256` / `ES256`).
- Return uniform `401` / `403` JSON error envelopes (`{"error": {"code": "...", "message": "...", "request_id": "..."}}`) without stack traces in production.

## 4. Idempotency Key Contract

For mutating `POST` endpoints:
1. Read `Idempotency-Key` header (UUIDv4, max 128 chars).
2. Hash `(tenant_id, route, idempotency_key)` and insert a lock record before side effects.
3. On duplicate key with matching payload hash, return the stored response; on mismatched payload hash, return `409 Conflict`.

## 5. Non-Root Multi-Stage Dockerfile Template

```dockerfile
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim AS runtime
RUN addgroup --system app && adduser --system --ingroup app app
WORKDIR /app
COPY --from=builder /install /usr/local
COPY app ./app
USER app
EXPOSE 8080
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
```
