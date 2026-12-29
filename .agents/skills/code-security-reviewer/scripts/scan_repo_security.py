#!/usr/bin/env python3
"""Static application security scanner for tracked source code files."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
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

# Dangerous virus/malware/macro file extensions and executable headers
DANGEROUS_MALWARE_EXTS = {
    ".exe", ".dll", ".scr", ".bat", ".cmd", ".com", ".pif", ".vbs", ".vbe",
    ".hta", ".msi", ".docm", ".xlsm", ".pptm", ".dmg", ".pkg",
}
EXECUTABLE_MAGIC_PREFIXES: tuple[tuple[bytes, str], ...] = (
    (b"\x7fELF", "ELF executable"),
    (b"\xcf\xfa\xed\xfe", "Mach-O 64-bit executable"),
    (b"\xfe\xed\xfa\xcf", "Mach-O 64-bit BE executable"),
    (b"\xce\xfa\xed\xfe", "Mach-O 32-bit executable"),
    (b"MZ", "PE/DOS executable"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "OLE/Office macro binary"),
)
DOUBLE_EXT_RE = re.compile(
    r"\.(?:pdf|png|jpg|jpeg|gif|svg|txt|md|doc|docx|xls|xlsx)\."
    r"(?:exe|dll|scr|bat|cmd|sh|bash|zsh|ps1|vbs|js|mjs|cjs|py|jar|hta|msi)$",
    re.IGNORECASE,
)
_EICAR_HEAD = b"X5O!P%@AP[4\\PZX54(P^)" + b"7CC)7}$EICAR-STANDARD-"

# Patterns constructed cleanly without embedding literal exploitable secrets or payloads.
# Tuple format: (severity, rule_id, regex, message, fix)
SECURITY_RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "HIGH",
        "HARDCODED_CREDENTIAL",
        re.compile(
            r"""(?i)\b(?:api_key|secret_key|jwt_secret|db_password|private_key|client_secret|access_token)\s*[:=]\s*['"][A-Za-z0-9_\-/+=]{16,}['"]"""
        ),
        "Hardcoded credential or secret literal in source code.",
        "Move the secret to an environment variable or secret manager and rotate the exposed credential.",
    ),
    (
        "CRITICAL",
        "EMBEDDED_PRIVATE_KEY",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Embedded PEM private key found in source code.",
        "Delete the private key from the repo, revoke/rotate it, and load keys from a secure runtime secret store.",
    ),
    (
        "HIGH",
        "SQL_STRING_INTERPOLATION",
        re.compile(
            r"""(?i)(?:execute|query|raw)\s*\(\s*(?:f['"]|`[^`]*\$\{|['"][^'"]*(?:SELECT|INSERT|UPDATE|DELETE)\b[^'"]*['"]\s*(?:\+|%\s*\(?|\.format\s*\())"""
        ),
        "Possible SQL query built with string interpolation/concatenation; use parameterized queries.",
        "Replace string interpolation with parameterized query placeholders (?, $1, or ORM bindings).",
    ),
    (
        "HIGH",
        "DYNAMIC_CODE_EXECUTION",
        re.compile(r"(?<![.\w])(?:ev" + r"al|ex" + r"ec)\s*\("),
        "Dynamic code execution detected; avoid untrusted input in dynamic interpreters.",
        "Replace dynamic code execution with safe parsers (json.loads, ast.literal_eval) or an explicit dispatch map.",
    ),
    (
        "HIGH",
        "SUBPROCESS_SHELL_MODE",
        re.compile(r"\bshell\s*=\s*True\b"),
        "Subprocess invoked with shell mode enabled; pass an argument list instead.",
        "Pass an argv list (e.g., ['cmd', arg]) with shell=False to prevent shell command injection.",
    ),
    (
        "HIGH",
        "INSECURE_TLS_DISABLED",
        re.compile(
            r"""(?:\bverify\s*=\s*False\b|\bInsecureSkipVerify\s*:\s*true\b|\brejectUnauthorized\s*:\s*false\b|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0['"]?)"""
        ),
        "TLS certificate verification is explicitly disabled.",
        "Re-enable TLS verification and configure a valid CA certificate bundle instead of disabling checks.",
    ),
    (
        "MEDIUM",
        "UNSAFE_YAML_LOAD",
        re.compile(r"\byaml\.load\s*\((?![^)]*Loader\s*=\s*(?:yaml\.)?SafeLoader)"),
        "Unsafe YAML loader without SafeLoader; use safe_load instead.",
        "Replace unsafe YAML load with yaml.safe_load to prevent arbitrary object deserialization.",
    ),
]


def run_clamav_scan(target: Path) -> dict[str, Any]:
    """Run local ClamAV (clamscan) if installed on PATH."""
    clam = shutil.which("clamscan")
    if not clam:
        return {"status": "NOT_INSTALLED", "findings": []}
    try:
        proc = subprocess.run(
            [clam, "--no-summary", "--infected", "-r", str(target)],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "ERROR", "reason": str(exc), "findings": []}

    findings: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        if " FOUND" in line and ":" in line:
            fpath_s, sig = line.rsplit(":", 1)
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule": "CLAMAV_MALWARE",
                    "file": fpath_s.strip(),
                    "line": None,
                    "message": f"ClamAV detected malware signature: {sig.strip()}",
                    "fix": "Quarantine and delete the infected file immediately; audit recent commits/dependencies.",
                }
            )
    if findings or proc.returncode == 1:
        return {"status": "INFECTED", "findings": findings}
    if proc.returncode == 0:
        return {"status": "CLEAN", "findings": []}
    return {"status": "ERROR", "reason": proc.stderr.strip()[:200], "findings": []}


def scan_repo(target: Path, skip_clamav: bool = False) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    scanned_files = 0
    self_script = Path(__file__).resolve()

    if target.is_file():
        all_files = [target]
        base = target.parent
    else:
        all_files = []
        base = target
        for dirpath, dirnames, filenames in os.walk(target):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            for fname in sorted(filenames):
                if fname.startswith("."):
                    continue
                all_files.append(cur / fname)

    for fpath in all_files:
        if fpath.resolve() == self_script or fpath.name == "scan_repo_security.py":
            continue
        rel = str(fpath.relative_to(base)) if fpath != base else fpath.name
        ext = fpath.suffix.lower()

        if ext in DANGEROUS_MALWARE_EXTS:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule": "MALWARE_FILE_EXT",
                    "file": rel,
                    "line": None,
                    "message": f"Unexpected executable/macro binary file ({ext}) in repository.",
                    "fix": "Remove the executable/macro binary from source control and replace with auditable source code.",
                }
            )
            continue

        if DOUBLE_EXT_RE.search(fpath.name):
            findings.append(
                {
                    "severity": "HIGH",
                    "rule": "DOUBLE_EXTENSION",
                    "file": rel,
                    "line": None,
                    "message": f"Double-extension masquerading filename detected: {rel}",
                    "fix": "Verify file contents and rename or delete the masquerading double-extension file.",
                }
            )

        try:
            head = fpath.read_bytes()[:4096]
        except OSError:
            continue

        if _EICAR_HEAD in head:
            findings.append(
                {
                    "severity": "CRITICAL",
                    "rule": "EICAR_TEST_SIGNATURE",
                    "file": rel,
                    "line": None,
                    "message": "EICAR antivirus test signature detected.",
                    "fix": "Delete the EICAR antivirus test file from the repository.",
                }
            )
            continue

        for magic, label in EXECUTABLE_MAGIC_PREFIXES:
            if head.startswith(magic):
                findings.append(
                    {
                        "severity": "CRITICAL",
                        "rule": "DISGUISED_EXECUTABLE",
                        "file": rel,
                        "line": None,
                        "message": f"Compiled executable/macro header ({label}) detected in repository.",
                        "fix": "Remove compiled binary/macro files from source control and build cleanly in CI.",
                    }
                )
                break

        if ext not in SOURCE_EXTS:
            continue

        scanned_files += 1
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", "//", "/*", "*")):
                continue
            for severity, rule_id, pattern, message, fix in SECURITY_RULES:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": severity,
                            "rule": rule_id,
                            "file": rel,
                            "line": lineno,
                            "message": message,
                            "fix": fix,
                        }
                    )

    clam = {"status": "SKIPPED", "findings": []} if skip_clamav else run_clamav_scan(target)
    findings.extend(clam.get("findings", []))

    crit_high = sum(1 for f in findings if f["severity"] in ("CRITICAL", "HIGH"))
    med = sum(1 for f in findings if f["severity"] == "MEDIUM")
    return {
        "status": "FAIL" if crit_high > 0 else "PASS",
        "target": str(target),
        "clamav": clam.get("status"),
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
    parser.add_argument(
        "--skip-clamav",
        action="store_true",
        help="Skip local ClamAV (clamscan) antivirus check even if installed.",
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

    report = scan_repo(target, skip_clamav=args.skip_clamav)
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
            f"(files={s['scanned_files']}, CRIT/HIGH={s['critical_high']}, MEDIUM={s['medium']}, clamav={report.get('clamav')})"
        )
        for f in report["findings"]:
            loc = f"{f['file']}:{f['line']}" if f.get("line") else f["file"]
            print(f"  {loc} [{f['severity']}][{f['rule']}] {f['message']}")
            if f.get("fix"):
                print(f"    -> Fix: {f['fix']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
