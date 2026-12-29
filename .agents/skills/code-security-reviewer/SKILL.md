---
name: code-security-reviewer
description: Performs differential git diff application security reviews, virus/malware file checks (disguised executables, macro/dropper extensions, double extensions, EICAR, optional ClamAV), insecure-default detection with concrete remediation fixes, and local dependency CVE checks via pip-audit, npm audit, or osv-scanner. Don't use for vetting AI agent skills/plugins (use skill-vetter instead).
---

# Application Code Security Reviewer

Use this skill to perform a focused, repeatable security review of application source code or pull request diffs before merging or deploying.

## Review Workflow

1. **Scope the Review (`git diff` + Connected Code)**:
   - Inspect changed hunks (`git diff origin/main...HEAD`) **and** read connected callers, callees, tests, and config to trace real data flow and expected load.
   - Prioritize new attack surface: auth/authz, input parsing, SQL/shell/template sinks, cryptography, and outbound HTTP calls.
   - On large PRs (`>= 15` files), run `codebase-graphify` (`impact`) on changed files to map upstream trust boundaries and downstream sinks before applying the OWASP checklist.
2. **Run Deterministic Local Security & Virus/Malware Scan**:
   - Run the bundled stdlib Python scanner across the target repository or changed directory (checks hardcoded secrets, SQL interpolation, dynamic eval/exec, shell=True, disabled TLS, unsafe YAML, **plus** virus/malware files—disguised executables, macro/dropper extensions, double-extension spoofing, EICAR signatures, and optional local `clamscan`—emitting a concrete `-> Fix:` for every finding):
     ```bash
     python3 .agents/skills/code-security-reviewer/scripts/scan_repo_security.py /path/to/repo
     python3 .agents/skills/code-security-reviewer/scripts/scan_repo_security.py /path/to/repo --json
     ```
   - Run `--help` for all options (`--json`, `--strict`, `--skip-clamav`).
3. **Check Local Dependency CVEs (When Tools Are Installed)**:
   - Python: `pip-audit` (or `uv run --with pip-audit pip-audit`)
   - Node.js: `npm audit --omit=dev`
   - Polyglot lockfiles: `osv-scanner scan -r .`
4. **Apply OWASP & Concrete-Case Gate**:
   - Walk through [references/owasp-and-diff-checklist.md](references/owasp-and-diff-checklist.md) for logic flaws static scanners miss (BOLA, SSRF, mass assignment, race conditions).
   - Require a concrete failure/exploit case before reporting a finding (no vague "consider" warnings); prefer minimal fixes that delete dead or risky code.
5. **Report Actionable Findings (Evidence & Scoping Gate)**:
   - Output `file:line [SEVERITY][RULE] <concrete exploit/failure path & impact> -> <minimal fix>`.
   - If reporting **no issues**, you **must** include an explicit scoping statement listing exact files/diffs reviewed, attack surfaces checked, scanners/CVE tools executed (with exit codes), and anything not covered.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "The static scanner returned 0 findings, so it's secure." | Static scans miss authz/BOLA, SSRF, and business-logic flaws; always run the OWASP diff check. |
| "It's an internal endpoint, so authz/validation isn't needed." | Internal services become pivot targets; enforce trust-boundary checks everywhere. |
| "I'll add generic 'consider hardening' warnings to be thorough." | Vague warnings cause alert fatigue; every finding requires a concrete exploit or failure path. |
