# OWASP & Differential Security Review Checklist

Use this checklist alongside `scripts/scan_repo_security.py` when reviewing application code or `git diff` hunks.

## 1. Injection & Execution Sinks

- **SQL Injection**: All SQL queries use parameterized placeholders (`$1`, `%s`, `?`, or ORM query builders)—zero string concatenation or f-strings inside `.execute()`.
- **Command Injection**: Subprocess calls pass argument arrays directly with shell mode disabled; user input is validated against strict allowlists before reaching external binaries.
- **Dynamic Code Execution**: No dynamic code evaluation or untrusted `pickle` / `yaml.load` (use `yaml.safe_load` and JSON).

## 2. Authentication, Authorization & Session Safety

- **BOLA / IDOR**: Every resource read/write verifies the authenticated subject's tenant and object ownership at the service or database (RLS) layer—never trust client-supplied `user_id` or `tenant_id`.
- **Privilege Escalation**: Admin/role checks are enforced centrally (deny by default) rather than hidden only in frontend UI.
- **Mass Assignment**: Request payloads are validated through explicit allowlisted schemas (Pydantic/Zod/struct tags) before updating ORM models.

## 3. Transport, Crypto & Secrets

- **TLS Verification**: Never disable certificate verification (`verify=False`, `InsecureSkipVerify: true`, `NODE_TLS_REJECT_UNAUTHORIZED=0`) in production code.
- **Secrets Hygiene**: Zero hardcoded API keys, JWT secrets, or PEM private keys in source or config templates.
- **Password Hashing**: Use Argon2id, scrypt, or bcrypt—never MD5/SHA-1/unsalted SHA-256.

## 4. SSRF & Outbound Requests

- Validate user-supplied URLs against explicit `https://` scheme and host allowlists; block cloud instance metadata endpoints, link-local addresses, and private RFC1918 ranges when fetching remote URLs.

## 5. Dependency & Lockfile Hygiene

- Confirm lockfiles (`package-lock.json`, `uv.lock`, `poetry.lock`, `go.sum`) are committed and scanned with `osv-scanner`, `pip-audit`, or `npm audit`.
