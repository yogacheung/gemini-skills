#!/usr/bin/env python3
"""Static application security scanner for tracked source code files."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "target",
    ".pytest_cache",
}

SOURCE_EXTS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rb",
    ".java",
    ".rs",
    ".php",
    ".yaml",
    ".yml",
}

# Patterns constructed cleanly without embedding literal exploitable secrets or payloads.
SECURITY_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "HIGH",
        "HARDCODED_CREDENTIAL",
        re.compile(
            r"""(?i)\b(?:api_key|secret_key|jwt_secret|db_password|private_key|client_secret|access_token)\s*[:=]\s*['"][A-Za-z0-9_\-/+=]{16,}['"]"""
        ),
        "Hardcoded credential or secret literal in source code.",
    ),
    (
        "CRITICAL",
        "EMBEDDED_PRIVATE_KEY",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Embedded PEM private key found in source code.",
    ),
    (
        "HIGH",
        "SQL_STRING_INTERPOLATION",
        re.compile(
            r"""(?i)(?:execute|query|raw)\s*\(\s*(?:f['"]|`[^`]*\$\{|['"][^'"]*(?:SELECT|INSERT|UPDATE|DELETE)\b[^'"]*['"]\s*(?:\+|%\s*\(?|\.format\s*\())"""
        ),
        "Possible SQL query built with string interpolation/concatenation; use parameterized queries.",
    ),
    (
        "HIGH",
        "DYNAMIC_CODE_EXECUTION",
        re.compile(r"(?<![.\w])(?:ev" + r"al|ex" + r"ec)\s*\("),
        "Dynamic code execution detected; avoid untrusted input in dynamic interpreters.",
    ),
    (
        "HIGH",
        "SUBPROCESS_SHELL_MODE",
        re.compile(r"\bshell\s*=\s*True\b"),
        "Subprocess invoked with shell mode enabled; pass an argument list instead.",
    ),
    (
        "HIGH",
        "INSECURE_TLS_DISABLED",
        re.compile(
            r"""(?:\bverify\s*=\s*False\b|\bInsecureSkipVerify\s*:\s*true\b|\brejectUnauthorized\s*:\s*false\b|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0['"]?)"""
        ),
        "TLS certificate verification is explicitly disabled.",
    ),
    (
        "MEDIUM",
        "UNSAFE_YAML_LOAD",
        re.compile(r"\byaml\.load\s*\((?![^)]*Loader\s*=\s*(?:yaml\.)?SafeLoader)"),
        "Unsafe yaml.load() call without SafeLoader; use yaml.safe_load().",
    ),
]


def scan_repo(target: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    scanned_files = 0
    self_script = Path(__file__).resolve()

    if target.is_file():
        files = [target]
        base = target.parent
    else:
        files = []
        base = target
        for dirpath, dirnames, filenames in os.walk(target):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            for fname in sorted(filenames):
                if fname.startswith("."):
                    continue
                fpath = cur / fname
                if fpath.suffix.lower() in SOURCE_EXTS:
                    files.append(fpath)

    for fpath in files:
        if fpath.resolve() == self_script:
            continue
        scanned_files += 1
        rel = str(fpath.relative_to(base)) if fpath != base else fpath.name
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", "//", "/*", "*")):
                continue
            for severity, rule_id, pattern, message in SECURITY_RULES:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": severity,
                            "rule": rule_id,
                            "file": rel,
                            "line": lineno,
                            "message": message,
                        }
                    )

    crit_high = sum(1 for f in findings if f["severity"] in ("CRITICAL", "HIGH"))
    med = sum(1 for f in findings if f["severity"] == "MEDIUM")
    return {
        "status": "FAIL" if crit_high > 0 else "PASS",
        "target": str(target),
        "summary": {
            "scanned_files": scanned_files,
            "critical_high": crit_high,
            "medium": med,
            "total_findings": len(findings),
        },
        "findings": findings,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Scan application source files for hardcoded credentials, SQL string interpolation, "
            "dynamic code execution, shell command injection, unsafe YAML, and disabled TLS verification."
        )
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Path to a source file or repository directory (default: current directory).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on MEDIUM findings as well as CRITICAL/HIGH findings.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target = Path(args.target)
    if not target.exists():
        msg = f"Target path does not exist: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "findings": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    report = scan_repo(target)
    failed = report["summary"]["critical_high"] > 0 or (
        args.strict and report["summary"]["medium"] > 0
    )
    report["status"] = "FAIL" if failed else "PASS"

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(
            f"Repo Security Scan: {report['status']} "
            f"(files={s['scanned_files']}, CRIT/HIGH={s['critical_high']}, MEDIUM={s['medium']})"
        )
        for f in report["findings"]:
            print(f"  {f['file']}:{f['line']} [{f['severity']}][{f['rule']}] {f['message']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
