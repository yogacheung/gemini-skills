#!/usr/bin/env python3
"""Scan a frontend source directory for common AI-generated UI slop tells."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SOURCE_EXTS = {".tsx", ".jsx", ".ts", ".js", ".css"}
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
GENERIC_FONT_RE = re.compile(r"\b(Inter|Roboto|Arial)\b")


def scan_directory(target: Path) -> dict:
    findings: list[dict] = []
    files_scanned = 0
    has_custom_font = False

    for path in sorted(target.rglob("*")):
        if not path.is_file() or path.suffix not in SOURCE_EXTS:
            continue
        if "node_modules" in path.parts or ".next" in path.parts:
            continue
        files_scanned += 1
        rel = str(path.relative_to(target))
        text = path.read_text(encoding="utf-8", errors="ignore")

        if "next/font" in text or "@font-face" in text or "--font-" in text:
            has_custom_font = True

        for idx, line in enumerate(text.splitlines(), start=1):
            if path.suffix in {".tsx", ".jsx"}:
                if GENERIC_FONT_RE.search(line) and "font-" in line:
                    findings.append(
                        {
                            "severity": "MEDIUM",
                            "rule": "GENERIC_FONT_DEFAULT",
                            "file": rel,
                            "line": idx,
                            "message": "Generic default font (Inter/Roboto/Arial) referenced; prefer intentional display/body font pairing.",
                        }
                    )
                if "bg-[#" in line or "text-[#" in line or "border-[#" in line:
                    hexes = HEX_RE.findall(line)
                    if hexes:
                        findings.append(
                            {
                                "severity": "LOW",
                                "rule": "HARDCODED_HEX_UTILITY",
                                "file": rel,
                                "line": idx,
                                "message": f"Hardcoded hex {hexes[0]} in JSX utility; prefer semantic CSS variable token.",
                            }
                        )

    if files_scanned > 0 and not has_custom_font:
        findings.append(
            {
                "severity": "MEDIUM",
                "rule": "MISSING_CUSTOM_FONT_PAIRING",
                "file": ".",
                "line": None,
                "message": "No next/font or custom @font-face / --font-* pairing detected.",
            }
        )

    high = sum(1 for f in findings if f["severity"] == "HIGH")
    medium = sum(1 for f in findings if f["severity"] == "MEDIUM")
    low = sum(1 for f in findings if f["severity"] == "LOW")
    return {
        "status": "PASS" if high == 0 and medium == 0 else "WARN",
        "target": str(target),
        "files_scanned": files_scanned,
        "summary": {"high": high, "medium": medium, "low": low, "total": len(findings)},
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan frontend source files for generic AI-slop design tells."
    )
    parser.add_argument("target", help="Path to frontend src directory")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"Error: directory not found: {target}", file=sys.stderr)
        return 2

    report = scan_directory(target)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"[{report['status']}] Scanned {report['files_scanned']} files: "
            f"{report['summary']['high']} HIGH, {report['summary']['medium']} MEDIUM, {report['summary']['low']} LOW"
        )
        for item in report["findings"]:
            loc = f"{item['file']}:{item['line']}" if item["line"] else item["file"]
            print(f"  - {loc} [{item['severity']}][{item['rule']}] {item['message']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
