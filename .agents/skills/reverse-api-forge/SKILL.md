---
name: reverse-api-forge
description: Reverse-engineers undocumented HTTP, REST, and GraphQL web APIs from browser HAR captures into redacted OpenAPI 3.1 specifications and typed production clients (Python, TypeScript, Go, or FastMCP server tools) with automatic secret scrubbing, path parameterization, pagination/auth detection, deterministic safe scanning (secret/PII/TLS/anti-bypass/malware checks with fixes), and contract verification. Use when turning an owned or authorized web app's network traffic into a clean API client or OpenAPI spec. Don't use for designing greenfield backend APIs from scratch (use enterprise-backend-api), building custom MCP servers without HAR capture (use mcp-server-builder), or bypassing CAPTCHAs, WAFs, or access controls.
---

# Reverse API Forge

Deterministically compiles browser `.har` traffic into redacted **OpenAPI 3.1** specifications and typed, production-ready API clients (**Python**, **TypeScript**, **Go**, or **FastMCP** tools) with zero raw secret leakage.

## Why This Improves on `reverse-api-engineer`

| Capability | Basic LLM HAR-to-Client | `reverse-api-forge` |
|---|---|---|
| HAR parsing & schema inference | Sends reduced HAR to LLM (token cost + drift) | Deterministic zero-dep Python compiler merges JSON Schemas across all responses & outputs valid **OpenAPI 3.1** |
| GraphQL endpoints | Often collapses `/graphql` into 1 generic POST | Splits by `operationName` (`POST /graphql#ListOrders`) with separate variable & response schemas |
| Path parameterization | Manual or inconsistent | Auto-normalizes UUIDs, integers, Mongo ObjectIds, and high-entropy slugs into `{id}` / `{uuid}` |
| Secret & PII redaction | Prompt-level sanitization | Deterministic pre-LLM scrubbing of Bearer/JWTs, Cookies, CSRF tokens, API keys, and sensitive fields |
| Generated targets | Generic wrappers | Typed **Python** (`httpx` + `429 Retry-After` backoff), **TypeScript** (strict `fetch`), **Go** (`net/http`), and **FastMCP** server stubs |

## Workflow

1. **Verify Scope & Capture Sanctioned HAR**:
   - Confirm the target site/app is owned by the user or explicitly authorized for API integration.
   - Obtain a `.har` capture via Chrome/Safari DevTools (**Network → Export HAR**), an existing `.har` file, or a local Playwright session (see [references/capture-and-compliance.md](references/capture-and-compliance.md)).
   - Never bypass CAPTCHAs, WAFs, Cloudflare/Turnstile challenges, or access controls.

2. **Compile & Redact HAR into OpenAPI 3.1 + Endpoint Spec**:
   - Always run the deterministic compiler **before** reading raw HAR JSON into context:
     ```bash
     python3 .agents/skills/reverse-api-forge/scripts/har_to_spec.py <capture.har> \
       --out-spec api_spec.json \
       --out-openapi openapi.json \
       --host <optional-api-host-filter> \
       --json
     ```
   - Review the compact redacted JSON summary: base URLs, detected auth schemes, parameterized endpoints, GraphQL operations, pagination patterns, and inferred schemas.

3. **Generate Typed Production Client (or FastMCP Server)**:
   - Scaffold the target client deterministically from `api_spec.json`:
     ```bash
     python3 .agents/skills/reverse-api-forge/scripts/generate_client.py api_spec.json \
       --lang python \
       --out-dir ./generated_client \
       --name ServiceClient \
       --json
     ```
   - Supported `--lang` values: `python`, `typescript`, `go`, `mcp`.
   - Refine method names, docstrings, pagination iterators, and edge-case error types using the redacted OpenAPI spec (see [references/schema-and-client-patterns.md](references/schema-and-client-patterns.md)).

4. **Safe Scan & Verify (Evidence Gate)**:
   - Run the bundled deterministic safe scanner across generated specs and client files to verify zero leaked JWTs/secrets/PII, zero disabled TLS or plaintext remote HTTP, zero CAPTCHA/WAF bypass code, and zero virus/malware files (prints concrete `-> Fix:` guidance for every finding):
     ```bash
     python3 .agents/skills/reverse-api-forge/scripts/safe_scan.py ./generated_client --strict --json
     ```
   - Syntax/type-check the generated client (`python3 -m py_compile`, `tsc --noEmit`, or `go vet`).
   - Run a dry-run/mock contract test (or authorized read-only GET smoke test with env-injected credentials) and report exact exit codes, endpoints verified, and any endpoints skipped (e.g., mutating POST/DELETE).

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "I'll just read the raw `.har` file directly instead of running `har_to_spec.py`." | Raw HAR files are megabytes of static assets and live session cookies. Always run `har_to_spec.py` first to strip noise and scrub secrets deterministically. |
| "I'll hardcode the captured Bearer token or Cookie so the example works right away." | Hardcoded credentials leak into repos and logs. Always bind auth to environment variables (`API_TOKEN`, `API_COOKIE`, `API_KEY`) and document them in `.env.example`. |
| "All `/graphql` calls share one URL, so one `post_graphql(query)` helper is enough." | A single untyped wrapper defeats the purpose of a typed client. Split GraphQL captures by `operationName` and generate typed methods per operation. |
| "The site has a bot challenge, let me add stealth headers or bypass it." | Never bypass CAPTCHAs, anti-bot gates, or access controls. Stop and ask the user to export a HAR from their own authenticated browser session or use an official API. |
| "Generated code looks clean, no need to compile or syntax-check it." | Unverified generated code routinely hides syntax or type mismatches. Always run the target language compiler/checker and cite the exact command output. |

## References

- Capture workflows, auth hygiene & legal boundaries: [references/capture-and-compliance.md](references/capture-and-compliance.md)
- GraphQL, pagination, CSRF refresh & contract testing: [references/schema-and-client-patterns.md](references/schema-and-client-patterns.md)

## Guardrails

- Operate strictly on owned, local, internal, or explicitly authorized web applications.
- Never embed captured cookies, JWTs, API keys, or personal data in generated code, specs, or tests.
- Never leave `__pycache__/` or temporary capture files inside the skill directory or repository.
