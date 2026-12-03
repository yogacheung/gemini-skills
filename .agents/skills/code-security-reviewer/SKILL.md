---
name: code-security-reviewer
description: Performs differential git diff application security reviews, detects insecure defaults (hardcoded credentials, SQL interpolation, dynamic code execution, shell command injection, disabled TLS verification), and runs local dependency CVE checks via pip-audit, npm audit, or osv-scanner. Don't use for vetting AI agent skills/plugins (use skill-vetter instead).
---

# Application Code Security Reviewer

Use this skill to perform a focused, repeatable security review of application source code or pull request diffs before merging or deploying.

## Review Workflow

1. **Scope the Review (`git diff` First)**:
   - For PRs or branches, inspect changed hunks (`git diff origin/main...HEAD`) to prioritize new attack surface: auth/authz, input parsing, SQL/shell/template sinks, cryptography, and outbound HTTP calls.
2. **Run Deterministic Local Static Scan**:
   - Run the bundled stdlib Python scanner across the target repository or changed directory (scans source code only; never reads live `.env` secret files):
     ```bash
     python3 .agents/skills/code-security-reviewer/scripts/scan_repo_security.py /path/to/repo
     python3 .agents/skills/code-security-reviewer/scripts/scan_repo_security.py /path/to/repo --json
     ```
   - Run `--help` for all options (`--json`, `--strict`).
3. **Check Local Dependency CVEs (When Tools Are Installed)**:
   - Python: `pip-audit` (or `uv run --with pip-audit pip-audit`)
   - Node.js: `npm audit --omit=dev`
   - Polyglot lockfiles: `osv-scanner scan -r .`
4. **Apply OWASP & Differential Checklist**:
   - Walk through [references/owasp-and-diff-checklist.md](references/owasp-and-diff-checklist.md) for logic flaws static scanners miss (broken object-level authorization, SSRF, mass assignment, race conditions).
5. **Report Actionable Findings**:
   - Output `file:line [SEVERITY][RULE] <impact> -> <minimal fix>` with verified reproduction or patch guidance.
