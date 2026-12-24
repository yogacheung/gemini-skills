# Schema Inference, Pagination, GraphQL & Contract Verification Patterns

## GraphQL Operations
- `har_to_spec.py` automatically splits `POST /graphql` calls by `operationName` (e.g., `POST /graphql#ListProjects`).
- When refining the generated client, preserve the exact `query` string and map `variables` to typed function arguments so callers never hand-write raw GraphQL strings.

## Pagination Helpers
When `har_to_spec.py` detects pagination (`cursor`, `page`, `offset`, or `link-header`), add a generator/async-iterator helper on top of the generated method:
- **Cursor**: loop until `next_cursor` is `None`/empty, with a configurable `max_pages` safety cap.
- **Page / Offset**: increment `page += 1` or `offset += limit` until `len(items) < limit` or `items` is empty.

## CSRF & Session Refresh
- If both `API_COOKIE` and `API_CSRF_TOKEN` appear in `auth_schemes`, perform a lightweight `GET` bootstrap call to read the CSRF cookie/header before mutating `POST`/`PUT`/`DELETE` calls.
- Respect `429 Too Many Requests` and `Retry-After` headers with capped exponential backoff.

## Contract Drift Verification
- Keep the generated `openapi.json` alongside your client.
- Write a fast unit test that replays sanitized fixture payloads against your typed client and verifies required response fields still match the OpenAPI 3.1 schema.
- For live smoke checks, limit automated runs to idempotent, read-only `GET` endpoints unless the user explicitly approves mutating calls.
