#!/usr/bin/env python3
"""Lint SQL, Alembic, and Prisma migration files for destructive locks and missing rollback notes."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
MIGRATION_EXTS = {".sql", ".py"}

SQL_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "HIGH",
        "DROP_COLUMN",
        re.compile(r"\bDROP\s+COLUMN\b", re.IGNORECASE),
        "Destructive DROP COLUMN detected; ensure expand-and-contract phases completed first.",
    ),
    (
        "HIGH",
        "DROP_TABLE",
        re.compile(r"\bDROP\s+TABLE\b", re.IGNORECASE),
        "Destructive DROP TABLE detected; confirm data archival and zero active readers.",
    ),
    (
        "HIGH",
        "ALTER_COLUMN_TYPE",
        re.compile(r"\bALTER\s+(?:COLUMN\s+\S+\s+(?:SET\s+DATA\s+)?TYPE|TYPE\s+\S+)\b", re.IGNORECASE),
        "ALTER TYPE / column type rewrite may hold an ACCESS EXCLUSIVE lock; prefer expand-and-contract.",
    ),
    (
        "HIGH",
        "NON_CONCURRENT_INDEX",
        re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE),
        "CREATE INDEX without CONCURRENTLY blocks table writes during index build.",
    ),
    (
        "MEDIUM",
        "NOT_NULL_WITHOUT_DEFAULT",
        re.compile(r"\bADD\s+COLUMN\b[^;\n]*\bNOT\s+NULL\b(?![^;\n]*\bDEFAULT\b)", re.IGNORECASE),
        "ADD COLUMN ... NOT NULL without DEFAULT fails on populated tables; add nullable first.",
    ),
]

ALEMBIC_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "HIGH",
        "ALEMBIC_DROP_COLUMN",
        re.compile(r"\bop\.drop_column\s*\("),
        "Alembic op.drop_column() is destructive; ensure expand-and-contract window completed.",
    ),
    (
        "HIGH",
        "ALEMBIC_DROP_TABLE",
        re.compile(r"\bop\.drop_table\s*\("),
        "Alembic op.drop_table() is destructive; confirm table is unused.",
    ),
    (
        "HIGH",
        "ALEMBIC_ALTER_TYPE",
        re.compile(r"\bop\.alter_column\s*\([^)]*\btype_\s*="),
        "Alembic op.alter_column(..., type_=...) may trigger a blocking table rewrite.",
    ),
    (
        "HIGH",
        "ALEMBIC_NON_CONCURRENT_INDEX",
        re.compile(r"\bop\.create_index\s*\((?![^)]*postgresql_concurrently\s*=\s*True)"),
        "Alembic op.create_index() without postgresql_concurrently=True blocks writes in Postgres.",
    ),
]

SQL_ROLLBACK_RE = re.compile(r"(?:--\s*(?:rollback|down|revert)|/\*\s*(?:rollback|down)\b)", re.IGNORECASE)
ALEMBIC_EMPTY_DOWNGRADE_RE = re.compile(r"def\s+downgrade\s*\(\s*\)\s*(?:->\s*None\s*)?:\s*(?:#[^\n]*\n\s*)*pass\b")


def discover_migrations(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(target):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for fname in sorted(filenames):
            fpath = cur / fname
            if fpath.suffix.lower() in MIGRATION_EXTS and fname != "__init__.py":
                files.append(fpath)
    return files


def lint_file(fpath: Path, base: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    rel = str(fpath.relative_to(base)) if fpath != base else fpath.name
    text = fpath.read_text(encoding="utf-8", errors="replace")
    suffix = fpath.suffix.lower()

    if suffix == ".sql":
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("--"):
                continue
            for severity, rule_id, pattern, msg in SQL_RULES:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": severity,
                            "rule": rule_id,
                            "file": rel,
                            "line": lineno,
                            "message": msg,
                        }
                    )
        if not SQL_ROLLBACK_RE.search(text):
            findings.append(
                {
                    "severity": "MEDIUM",
                    "rule": "MISSING_ROLLBACK_NOTE",
                    "file": rel,
                    "line": None,
                    "message": "SQL migration is missing a '-- rollback' / '-- down' comment section.",
                }
            )
    elif suffix == ".py":
        is_alembic = "from alembic import op" in text or "op." in text
        if not is_alembic:
            return findings
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            for severity, rule_id, pattern, msg in ALEMBIC_RULES:
                if pattern.search(line):
                    findings.append(
                        {
                            "severity": severity,
                            "rule": rule_id,
                            "file": rel,
                            "line": lineno,
                            "message": msg,
                        }
                    )
        if ALEMBIC_EMPTY_DOWNGRADE_RE.search(text):
            findings.append(
                {
                    "severity": "MEDIUM",
                    "rule": "EMPTY_ALEMBIC_DOWNGRADE",
                    "file": rel,
                    "line": None,
                    "message": "Alembic migration has an empty downgrade() stub ('pass').",
                }
            )

    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Lint SQL, Prisma, and Alembic migration files for destructive locks "
            "(DROP COLUMN, ALTER TYPE, non-CONCURRENTLY indexes) and missing rollback notes."
        )
    )
    parser.add_argument(
        "target",
        help="Path to a migration file or directory of migrations.",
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
    if not target.exists():
        msg = f"Target path does not exist: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "findings": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    files = discover_migrations(target)
    base = target.parent if target.is_file() else target
    findings: list[dict[str, Any]] = []
    for f in files:
        findings.extend(lint_file(f, base))

    high_count = sum(1 for item in findings if item["severity"] == "HIGH")
    med_count = sum(1 for item in findings if item["severity"] == "MEDIUM")
    failed = high_count > 0 or (args.strict and med_count > 0)

    report = {
        "status": "FAIL" if failed else "PASS",
        "target": str(target),
        "summary": {
            "scanned_files": len(files),
            "high": high_count,
            "medium": med_count,
            "total_findings": len(findings),
        },
        "findings": findings,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(
            f"Migration Lint: {report['status']} "
            f"(files={s['scanned_files']}, HIGH={s['high']}, MEDIUM={s['medium']})"
        )
        for item in findings:
            loc = f"{item['file']}:{item['line']}" if item.get("line") else item["file"]
            print(f"  [{item['severity']}][{item['rule']}] {loc} - {item['message']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
