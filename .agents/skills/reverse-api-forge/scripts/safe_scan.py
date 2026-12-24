#!/usr/bin/env python3
"""Deterministic safe scanner for reverse-api-forge specs, OpenAPI files, and generated clients."""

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

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}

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
    r"\.(?:har|json|yaml|yml|pdf|png|txt|md)\."
    r"(?:exe|dll|scr|bat|cmd|sh|bash|zsh|ps1|vbs|js|py|jar|hta|msi)$",
    re.IGNORECASE,
)
_EICAR_HEAD = b"X5O!P%@AP[4\\PZX54(P^)" + b"7CC)7}$EICAR-STANDARD-"

TEXT_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".json", ".yaml", ".yml",
    ".example", ".md", ".txt", ".toml", ".cfg", ".ini",
}

SAFE_EMAIL_DOMAINS = {"example.com", "example.org", "example.net", "test.local", "localhost"}

# (severity, rule_id, regex, message, fix)
SCAN_RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "CRITICAL",
        "LEAKED_JWT",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
        "Raw JWT token leaked in spec or generated client.",
        "Replace raw JWT with an environment variable (e.g., os.getenv('API_TOKEN')) and re-run har_to_spec.py redaction.",
    ),
    (
        "CRITICAL",
        "LEAKED_AUTH_HEADER",
        re.compile(r"""(?i)['"]Authorization['"]\s*[:=]\s*['"](?:Bearer|Basic)\s+[A-Za-z0-9._\-+/=]{12,}['"]"""),
        "Hardcoded Authorization header value detected.",
        "Bind Authorization to an environment variable at runtime instead of embedding captured credentials.",
    ),
    (
        "CRITICAL",
        "LEAKED_CLOUD_KEY",
        re.compile(r"\b(?:AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk_live_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]{10,})\b"),
        "Cloud or SaaS API key literal detected.",
        "Remove the key immediately, rotate it with the provider, and load via environment variables.",
    ),
    (
        "CRITICAL",
        "EMBEDDED_PRIVATE_KEY",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Embedded PEM private key detected.",
        "Delete the private key from generated files and load signing keys from a secret store.",
    ),
    (
        "HIGH",
        "HARDCODED_SECRET_LITERAL",
        re.compile(
            r"""(?i)\b(?:api_key|secret_key|access_token|session_cookie|csrf_token|client_secret|password)\s*[:=]\s*['"](?!replace_me|REDACTED|<REDACTED>)[A-Za-z0-9._\-+/=]{16,}['"]"""
        ),
        "Hardcoded secret or session credential literal detected.",
        "Replace with placeholder 'replace_me' in .env.example and read from os.getenv()/process.env in client code.",
    ),
    (
        "CRITICAL",
        "TLS_DISABLED",
        re.compile(r"""(?:\bverify\s*=\s*False\b|\bInsecureSkipVerify\s*:\s*true\b|\brejectUnauthorized\s*:\s*false\b|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0['"]?)"""),
        "TLS certificate verification is disabled in generated client.",
        "Remove insecure TLS bypass flags and trust the system CA bundle.",
    ),
    (
        "HIGH",
        "INSECURE_HTTP_REMOTE",
        re.compile(r"""http://(?!(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.))[a-zA-Z0-9.-]+"""),
        "Plaintext remote HTTP URL detected (non-localhost).",
        "Switch the API base URL to https:// so credentials and payloads are encrypted in transit.",
    ),
    (
        "HIGH",
        "ANTI_BYPASS_SIGNAL",
        re.compile(r"(?i)\b(?:2captcha|anticaptcha|capsolver|cloudscraper|undetected_chromedriver|cf_clearance)\b"),
        "Prohibited CAPTCHA/WAF bypass library or clearance token reference detected.",
        "Remove anti-bot/CAPTCHA bypass logic; operate only on authorized APIs or user-exported browser HARs.",
    ),
    (
        "HIGH",
        "UNSAFE_EXECUTION",
        re.compile(r"(?:\bshell\s*=\s*True\b|(?<![.\w])(?:ev" + r"al|ex" + r"ec)\s*\()"),
        "Unsafe shell execution or dynamic code evaluation detected in generated client.",
        "Use typed HTTP client calls and JSON parsers without shell mode or dynamic code execution.",
    ),
    (
        "MEDIUM",
        "LEAKED_SSN_PII",
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "Possible SSN-like PII string detected in output artifact.",
        "Scrub PII from specs/examples before sharing or committing generated artifacts.",
    ),
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")


def run_clamav(target: Path) -> dict[str, Any]:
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
                    "fix": "Quarantine and delete the infected file immediately.",
                }
            )
    if findings or proc.returncode == 1:
        return {"status": "INFECTED", "findings": findings}
    return {"status": "CLEAN" if proc.returncode == 0 else "ERROR", "findings": []}


def scan_target(target: Path, skip_clamav: bool = False) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    scanned_files = 0
    self_script = Path(__file__).resolve()

    if target.is_file():
        files = [target]
        base = target.parent
    else:
        files = []
        base = target
        for root, dirs, fnames in os.walk(target):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            rpath = Path(root)
            for fn in sorted(fnames):
                files.append(rpath / fn)

    for fpath in files:
        if fpath.resolve() == self_script:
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
                    "message": f"Dangerous executable/macro file ({ext}) found in output directory.",
                    "fix": "Delete the executable/macro file; keep only plain-text OpenAPI specs and typed client code.",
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
                    "message": f"Masquerading double-extension filename detected: {rel}",
                    "fix": "Inspect and delete or rename the suspicious double-extension file.",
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
                    "fix": "Remove the EICAR test payload from the directory.",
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
                        "message": f"Disguised binary/macro header ({label}) detected in {rel}.",
                        "fix": "Delete the disguised binary immediately and regenerate artifacts from a clean HAR.",
                    }
                )
                break

        # Never read live hidden dotfiles; scan tracked source/spec/example files only
        if fpath.name.startswith(".") and not fpath.name.endswith(".example"):
            continue
        if ext not in TEXT_EXTS:
            continue

        scanned_files += 1
        try:
            text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            for severity, rule_id, pattern, message, fix in SCAN_RULES:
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
            for m in EMAIL_RE.finditer(line):
                domain = m.group(1).lower()
                if domain not in SAFE_EMAIL_DOMAINS:
                    findings.append(
                        {
                            "severity": "MEDIUM",
                            "rule": "LEAKED_EMAIL_PII",
                            "file": rel,
                            "line": lineno,
                            "message": f"Non-placeholder email address (@{domain}) found in artifact.",
                            "fix": "Replace real email addresses with user@example.com before committing or sharing.",
                        }
                    )

    clam = {"status": "SKIPPED", "findings": []} if skip_clamav else run_clamav(target)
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="safe_scan.py",
        description=(
            "Safe-scan reverse-api-forge specs, OpenAPI JSON, and generated clients for leaked JWTs/secrets, "
            "PII, insecure HTTP/TLS, CAPTCHA/WAF bypass code, and virus/malware files."
        ),
    )
    parser.add_argument("target", help="File or directory to scan (e.g., generated_client/ or openapi.json).")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument("--strict", action="store_true", help="Fail on MEDIUM findings (e.g., PII) as well.")
    parser.add_argument("--skip-clamav", action="store_true", help="Skip local ClamAV (clamscan) check.")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.exists():
        msg = f"Target does not exist: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "findings": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    report = scan_target(target, skip_clamav=args.skip_clamav)
    failed = report["summary"]["critical_high"] > 0 or (args.strict and report["summary"]["medium"] > 0)
    report["status"] = "FAIL" if failed else "PASS"

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(
            f"Reverse-API Safe Scan: {report['status']} "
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
