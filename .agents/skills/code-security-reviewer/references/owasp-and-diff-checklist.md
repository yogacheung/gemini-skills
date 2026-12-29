# OWASP & Differential Security Review Checklist

Use this checklist alongside `scripts/scan_repo_security.py` when reviewing application code or `git diff` hunks.

## 1. Injection & Execution Sinks

- **SQL Injection**: All SQL queries use parameterized placeholders (`$1`, `%s`, `?`, or ORM query builders)—zero string concatenation or f-strings inside `.execute()`.
- **Command Injection**: Subprocess calls pass argument arrays directly with shell mode disabled; user input is validated against strict allowlists before reaching external binaries.
- **Dynamic Code Execution**: No dynamic code evaluation or untrusted `pickle` / `yaml.load` (use `yaml.safe_load` and JSON).
- **DOM `innerHTML` & Strict CSP**: Audit *all* frontend modules—including secondary FX, toast, and tooltip helpers—for unescaped user-controlled fields (`displayName`, room names, chat) in `innerHTML`. Replace inline HTML handlers (`onsubmit`, `onclick`) with `addEventListener` so `Content-Security-Policy` enforces `script-src 'self'` without `'unsafe-inline'`.

## 2. Authentication, Authorization & Session Safety

- **BOLA / IDOR**: Every resource read/write and WebSocket subscribe/action verifies the authenticated subject's tenant and object membership at the service or database (RLS) layer—never trust client-supplied `user_id` or `tenant_id`.
- **Reverse Proxy & Rate Limiting**: Behind Nginx or load balancers, enable `app.set('trust proxy', 1)` (or equivalent) so IP rate limiters key on real client IPs (`X-Forwarded-For`) instead of collapsing all users to `127.0.0.1`. Rate-limit authenticated write endpoints (room creation, match/form submissions) in addition to auth endpoints.
- **WebSocket Frame Caps**: Configure an explicit `maxPayload` (e.g. `64 * 1024`) on WebSocket servers instead of relying on multi-megabyte library defaults, and wrap `JSON.parse` defensively.
- **Privilege Escalation**: Admin/role checks are enforced centrally (deny by default) rather than hidden only in frontend UI.
- **Mass Assignment**: Request payloads are validated through explicit allowlisted schemas (Pydantic/Zod/struct tags) before updating ORM models.

## 3. Transport, Crypto & Secrets

- **TLS Verification**: Never disable certificate verification (`verify=False`, `InsecureSkipVerify: true`, `NODE_TLS_REJECT_UNAUTHORIZED=0`) in production code.
- **Secrets & Public Repo Hygiene**: Zero hardcoded API keys, JWT secrets, PEM private keys, local machine paths (`file:///Users/...`), runtime database snapshots, or internal third-party reference PDFs tracked in Git.
- **Password Hashing**: Use Argon2id, scrypt, or bcrypt—never MD5/SHA-1/unsalted SHA-256.

## 4. SSRF & Outbound Requests

- Validate user-supplied URLs against explicit `https://` scheme and host allowlists; block cloud instance metadata endpoints, link-local addresses, and private RFC1918 ranges when fetching remote URLs.

## 5. Dependency & Lockfile Hygiene

- Confirm lockfiles (`package-lock.json`, `uv.lock`, `poetry.lock`, `go.sum`) are committed and scanned with `osv-scanner`, `pip-audit`, or `npm audit`.
