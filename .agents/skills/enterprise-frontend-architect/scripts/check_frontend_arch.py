#!/usr/bin/env python3
"""Audit Next.js/React projects for security headers, NEXT_PUBLIC_ secret leaks, and App Router boundaries."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {"node_modules", ".next", ".git", "dist", "build", "coverage", "__pycache__"}

NEXT_PUBLIC_SECRET_RE = re.compile(
    r"\bNEXT_PUBLIC_[A-Z0-9_]*(?:SECRET|PRIVATE|TOKEN|PASSWORD|PASSWD|API_KEY|SERVICE_ROLE|DATABASE_URL|DB_URL|AUTH_KEY)\b"
)

REQUIRED_HEADERS = (
    "Content-Security-Policy",
    "X-Content-Type-Options",
    "Referrer-Policy",
)

SCAN_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".example", ".sample", ".template"}


def find_app_dir(root: Path) -> Path | None:
    for candidate in (root / "src" / "app", root / "app"):
        if candidate.is_dir():
            return candidate
    return None


def find_header_sources(root: Path) -> list[Path]:
    candidates = [
        "next.config.ts",
        "next.config.mjs",
        "next.config.js",
        "next.config.cjs",
        "middleware.ts",
        "middleware.js",
        "src/middleware.ts",
        "src/middleware.js",
        "vercel.json",
    ]
    return [root / c for c in candidates if (root / c).is_file()]


def scan_project(root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    # 1. Check security headers in Next.js config / middleware
    header_files = find_header_sources(root)
    combined_header_text = ""
    for hf in header_files:
        combined_header_text += "\n" + hf.read_text(encoding="utf-8", errors="replace")

    if not header_files:
        findings.append(
            {
                "severity": "HIGH",
                "rule": "MISSING_SECURITY_HEADERS_CONFIG",
                "file": ".",
                "line": None,
                "message": "No next.config.*, middleware.*, or vercel.json found to configure CSP/security headers.",
            }
        )
    else:
        for hdr in REQUIRED_HEADERS:
            if hdr.lower() not in combined_header_text.lower():
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "MISSING_SECURITY_HEADER",
                        "file": str(header_files[0].relative_to(root)),
                        "line": None,
                        "message": f"Security header '{hdr}' not found in Next.js config or middleware.",
                    }
                )

    # 2. Check App Router error and loading boundaries
    app_dir = find_app_dir(root)
    if app_dir is not None:
        rel_app = str(app_dir.relative_to(root))
        has_error = any((app_dir / name).is_file() for name in ("error.tsx", "error.jsx", "global-error.tsx"))
        has_loading = any((app_dir / name).is_file() for name in ("loading.tsx", "loading.jsx"))
        if not has_error:
            findings.append(
                {
                    "severity": "MEDIUM",
                    "rule": "MISSING_ERROR_BOUNDARY",
                    "file": rel_app,
                    "line": None,
                    "message": f"Missing error.tsx/global-error.tsx boundary under {rel_app}/.",
                }
            )
        if not has_loading:
            findings.append(
                {
                    "severity": "MEDIUM",
                    "rule": "MISSING_LOADING_BOUNDARY",
                    "file": rel_app,
                    "line": None,
                    "message": f"Missing loading.tsx streaming boundary under {rel_app}/.",
                }
            )

    # 3. Scan source and env template files for NEXT_PUBLIC_ secret leaks
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            fpath = cur / fname
            if fpath.suffix.lower() not in SCAN_EXTS:
                continue
            rel = str(fpath.relative_to(root))
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for lineno, line in enumerate(text.splitlines(), start=1):
                match = NEXT_PUBLIC_SECRET_RE.search(line)
                if match:
                    findings.append(
                        {
                            "severity": "HIGH",
                            "rule": "CLIENT_ENV_SECRET_LEAK",
                            "file": rel,
                            "line": lineno,
                            "message": f"Potential secret exposed to browser bundle via '{match.group(0)}'.",
                        }
                    )

    high_count = sum(1 for f in findings if f["severity"] == "HIGH")
    med_count = sum(1 for f in findings if f["severity"] == "MEDIUM")
    return {
        "status": "FAIL" if high_count > 0 else "PASS",
        "target": str(root),
        "summary": {
            "high": high_count,
            "medium": med_count,
            "total_findings": len(findings),
        },
        "findings": findings,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit a Next.js/React project for missing CSP/security headers, "
            "NEXT_PUBLIC_ secret leaks, and missing App Router error/loading boundaries."
        )
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Path to the frontend project root directory (default: current directory).",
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

    report = scan_project(target)
    failed = report["summary"]["high"] > 0 or (args.strict and report["summary"]["medium"] > 0)
    report["status"] = "FAIL" if failed else "PASS"

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(f"Frontend Architecture Check: {report['status']} (HIGH={s['high']}, MEDIUM={s['medium']})")
        for f in report["findings"]:
            loc = f"{f['file']}:{f['line']}" if f.get("line") else f["file"]
            print(f"  [{f['severity']}][{f['rule']}] {loc} - {f['message']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
