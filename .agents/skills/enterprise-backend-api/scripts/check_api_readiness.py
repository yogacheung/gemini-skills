#!/usr/bin/env python3
"""Audit backend API projects for hardcoded secrets, missing probes, permissive CORS, and root Dockerfiles."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".pytest_cache"}
CODE_EXTS = {".py", ".ts", ".js", ".mjs", ".cjs", ".go", ".java", ".rb", ".rs", ".yaml", ".yml", ".toml"}

# Hardcoded secret patterns (structured to avoid literal test secrets in this file)
SECRET_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "HARDCODED_SECRET_ASSIGNMENT",
        re.compile(
            r"""(?i)\b(?:api_key|secret_key|jwt_secret|db_password|private_key|client_secret)\s*[:=]\s*['"][A-Za-z0-9_\-/+=]{16,}['"]"""
        ),
        "Hardcoded secret or credential literal detected in source code.",
    ),
    (
        "PRIVATE_KEY_HEADER",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Embedded PEM private key detected in repository.",
    ),
    (
        "HARDCODED_PROVIDER_KEY",
        re.compile(r"""(?:\bAKIA[0-9A-Z]{16}\b|\bsk-(?:live|test|proj)-[A-Za-z0-9]{16,}\b|\bghp_[A-Za-z0-9]{20,}\b)"""),
        "Provider-prefixed API token or access key literal detected.",
    ),
]

HEALTH_RE = re.compile(r"""['"/](?:healthz|health|livez)\b""")
READY_RE = re.compile(r"""['"/](?:readyz|ready)\b""")
CORS_WILDCARD_RE = re.compile(
    r"""(?:allow_origins\s*=\s*\[\s*['"]\*['"]\s*\]|origin\s*:\s*(?:['"]\*['"]|true)|Access-Control-Allow-Origin['"]?\s*[:=,]\s*['"]\*['"])""",
    re.IGNORECASE,
)
CORS_CREDS_RE = re.compile(
    r"""(?:allow_credentials\s*=\s*True|credentials\s*:\s*true|Access-Control-Allow-Credentials['"]?\s*[:=,]\s*['"]?true)""",
    re.IGNORECASE,
)
DOCKER_USER_RE = re.compile(r"^\s*USER\s+(\S+)", re.IGNORECASE)


def audit_dockerfiles(root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            if fname != "Dockerfile" and not fname.startswith("Dockerfile.") and not fname.endswith(".Dockerfile"):
                continue
            fpath = cur / fname
            rel = str(fpath.relative_to(root))
            text = fpath.read_text(encoding="utf-8", errors="replace")
            last_user: str | None = None
            last_user_line: int | None = None
            for lineno, line in enumerate(text.splitlines(), start=1):
                match = DOCKER_USER_RE.match(line)
                if match:
                    last_user = match.group(1).strip()
                    last_user_line = lineno
            if last_user is None:
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "DOCKERFILE_ROOT_USER",
                        "file": rel,
                        "line": None,
                        "message": "Dockerfile has no non-root USER directive; container will run as root.",
                    }
                )
            elif last_user.lower() in ("root", "0", "0:0"):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "DOCKERFILE_ROOT_USER",
                        "file": rel,
                        "line": last_user_line,
                        "message": f"Final Dockerfile USER is '{last_user}'; switch to a non-root user.",
                    }
                )
    return findings


def scan_backend(root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    found_health = False
    found_ready = False
    scanned_code_files = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            fpath = cur / fname
            if fpath.suffix.lower() not in CODE_EXTS:
                continue
            scanned_code_files += 1
            rel = str(fpath.relative_to(root))
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            if HEALTH_RE.search(text):
                found_health = True
            if READY_RE.search(text):
                found_ready = True

            if CORS_WILDCARD_RE.search(text) and CORS_CREDS_RE.search(text):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "PERMISSIVE_CORS_WITH_CREDENTIALS",
                        "file": rel,
                        "line": None,
                        "message": "Wildcard CORS origin ('*') combined with credentials enabled.",
                    }
                )

            for lineno, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if stripped.startswith(("#", "//", "*")):
                    continue
                for rule_id, pattern, msg in SECRET_PATTERNS:
                    if pattern.search(line):
                        findings.append(
                            {
                                "severity": "HIGH",
                                "rule": rule_id,
                                "file": rel,
                                "line": lineno,
                                "message": msg,
                            }
                        )

    if scanned_code_files > 0 and not found_health:
        findings.append(
            {
                "severity": "MEDIUM",
                "rule": "MISSING_HEALTH_PROBE",
                "file": ".",
                "line": None,
                "message": "No liveness endpoint (/healthz or /health) detected across backend source files.",
            }
        )
    if scanned_code_files > 0 and not found_ready:
        findings.append(
            {
                "severity": "MEDIUM",
                "rule": "MISSING_READY_PROBE",
                "file": ".",
                "line": None,
                "message": "No readiness endpoint (/readyz or /ready) detected across backend source files.",
            }
        )

    findings.extend(audit_dockerfiles(root))

    high_count = sum(1 for f in findings if f["severity"] == "HIGH")
    med_count = sum(1 for f in findings if f["severity"] == "MEDIUM")
    return {
        "status": "FAIL" if high_count > 0 else "PASS",
        "target": str(root),
        "summary": {
            "scanned_code_files": scanned_code_files,
            "high": high_count,
            "medium": med_count,
            "total_findings": len(findings),
        },
        "findings": findings,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit backend API repositories for hardcoded secrets, missing /healthz and /readyz probes, "
            "permissive CORS with credentials, and root-user Dockerfiles."
        )
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Path to the backend service directory (default: current directory).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on MEDIUM findings as well as HIGH findings.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target = Path(args.target)
    if not target.is_dir():
        msg = f"Target directory does not exist: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "findings": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    report = scan_backend(target)
    failed = report["summary"]["high"] > 0 or (args.strict and report["summary"]["medium"] > 0)
    report["status"] = "FAIL" if failed else "PASS"

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(
            f"Backend API Readiness: {report['status']} "
            f"(files={s['scanned_code_files']}, HIGH={s['high']}, MEDIUM={s['medium']})"
        )
        for f in report["findings"]:
            loc = f"{f['file']}:{f['line']}" if f.get("line") else f["file"]
            print(f"  [{f['severity']}][{f['rule']}] {loc} - {f['message']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
