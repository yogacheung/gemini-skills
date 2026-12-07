#!/usr/bin/env python3
"""Check LaTeX, BibTeX, and Markdown files for citation and reference integrity."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

CITE_RE = re.compile(r"\\(?:cite|citep|citet|parencite|textcite|autocite)\*?\{([^}]+)\}")
BIB_ENTRY_RE = re.compile(r"@([a-zA-Z]+)\s*\{\s*([^,\s]+)\s*,")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
ARXIV_RE = re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)\b", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TBD|TODO|XXXX|0000\.00000|example\.com|placeholder)\b", re.IGNORECASE
)
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "build", "dist"}


def collect_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    files: list[Path] = []
    for path in sorted(target.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and path.suffix.lower() in {".tex", ".bib", ".md"}:
            files.append(path)
    return files


def check_target(target: Path) -> dict[str, Any]:
    files = collect_files(target)
    cited_keys: dict[str, list[str]] = {}
    bib_keys: dict[str, str] = {}
    errors: list[str] = []
    warnings: list[str] = []

    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            warnings.append(f"{path}: skipped non-UTF-8 file.")
            continue

        suffix = path.suffix.lower()
        if suffix == ".bib":
            for match in BIB_ENTRY_RE.finditer(text):
                entry_type = match.group(1).lower()
                if entry_type in {"comment", "preamble", "string"}:
                    continue
                key = match.group(2).strip()
                if key in bib_keys:
                    errors.append(f"{path}: duplicate BibTeX key '{key}' (also in {bib_keys[key]}).")
                else:
                    bib_keys[key] = str(path)

        if suffix == ".tex":
            for match in CITE_RE.finditer(text):
                for raw_key in match.group(1).split(","):
                    key = raw_key.strip()
                    if key:
                        cited_keys.setdefault(key, []).append(str(path))

        for line_no, line in enumerate(text.splitlines(), start=1):
            if PLACEHOLDER_RE.search(line):
                errors.append(f"{path}:{line_no}: placeholder citation/URL marker detected.")
            if "doi.org/" in line and not DOI_RE.search(line):
                warnings.append(f"{path}:{line_no}: doi.org link does not match standard 10.xxxx/... pattern.")
            if "arxiv" in line.lower() and "arxiv.org" not in line.lower() and "arXiv:" in line:
                if not ARXIV_RE.search(line):
                    warnings.append(f"{path}:{line_no}: malformed arXiv identifier.")
            for url in URL_RE.findall(line):
                if url.endswith((".", ",")):
                    warnings.append(f"{path}:{line_no}: trailing punctuation on URL '{url}'.")

    if bib_keys:
        for key, locations in sorted(cited_keys.items()):
            if key not in bib_keys:
                errors.append(f"Undefined citation key '\\cite{{{key}}}' referenced in {locations[0]}.")
        for key, bib_path in sorted(bib_keys.items()):
            if key not in cited_keys and any(f.suffix.lower() == ".tex" for f in files):
                warnings.append(f"{bib_path}: unused BibTeX entry '{key}'.")
    elif cited_keys:
        warnings.append("LaTeX \\cite{...} keys found, but no .bib file was discovered in target.")

    status = "FAIL" if errors else "PASS"
    return {
        "status": status,
        "target": str(target),
        "files_scanned": len(files),
        "bib_entries": len(bib_keys),
        "unique_cited_keys": len(cited_keys),
        "errors": errors,
        "warnings": warnings,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify LaTeX, BibTeX, and Markdown citations for undefined keys and placeholders."
    )
    parser.add_argument("target", help="Path to a .tex/.bib/.md file or manuscript directory.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    target = Path(args.target)
    if not target.exists():
        msg = f"Target path does not exist: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    report = check_target(target)
    if args.strict and report["warnings"]:
        report["status"] = "FAIL"

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"Citation Check: {report['status']} "
            f"(files={report['files_scanned']}, bib={report['bib_entries']}, cited={report['unique_cited_keys']})"
        )
        for err in report["errors"]:
            print(f"  ERROR: {err}")
        for warn in report["warnings"]:
            print(f"  WARN:  {warn}")

    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
