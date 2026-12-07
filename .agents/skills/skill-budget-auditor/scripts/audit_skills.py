#!/usr/bin/env python3
"""Audit Agent Skills for Antigravity spec compliance and token/size budgets."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NEGATIVE_TRIGGER_RE = re.compile(
    r"\b(?:don['’]t\s+use|do\s+not\s+use|avoid\s+using|not\s+for|never\s+use)\b",
    re.IGNORECASE,
)
ALLOWED_SPEC_FIELDS = frozenset(
    {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
)
HARDCODED_LOCAL_PATH_RE = re.compile(
    r"(?:/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:\\\\Users\\\\[A-Za-z0-9._-]+\\\\)"
)

DEFAULT_MAX_LINES = 500
DEFAULT_WARN_LINES = 450
DEFAULT_MAX_BYTES = 24_576  # 24 KB
DEFAULT_WARN_BYTES = 20_480  # 20 KB
DEFAULT_MAX_DESC_CHARS = 1_024
DEFAULT_MAX_NAME_CHARS = 64
DEFAULT_BUDGET_TOKENS = 20_000


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    """Parse simple YAML frontmatter from SKILL.md without third-party dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "Missing opening '---' YAML frontmatter delimiter."

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "Missing closing '---' YAML frontmatter delimiter."

    fm_lines = lines[1:end_idx]
    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        if ":" not in raw:
            i += 1
            continue

        key, rest = raw.split(":", 1)
        key = key.strip()
        val = rest.strip()

        if val in (">", "|", ">-", "|-"):
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.startswith((" ", "\t")) or nxt.strip() == "":
                    block_lines.append(nxt.strip())
                    i += 1
                else:
                    break
            joiner = " " if val.startswith(">") else "\n"
            data[key] = joiner.join(line for line in block_lines if line).strip()
            continue

        # Strip matching surrounding quotes
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        data[key] = val
        i += 1

    return data, None


def discover_skill_dirs(target: Path) -> list[Path]:
    """Return a sorted list of skill directories under target (or target itself)."""
    if target.is_file() and target.name == "SKILL.md":
        return [target.parent]
    if (target / "SKILL.md").exists() or (target / "SKILL.md").is_symlink():
        return [target]
    if not target.is_dir():
        return []

    skills: list[Path] = []
    for entry in sorted(target.iterdir(), key=lambda p: p.name):
        if entry.name.startswith("."):
            continue
        if entry.is_dir() or entry.is_symlink():
            skills.append(entry)
    return skills


def check_symlinks(skill_dir: Path) -> tuple[list[str], list[str]]:
    """Detect broken, nested, or escaping symlinks for a skill directory."""
    errors: list[str] = []
    warnings: list[str] = []

    if skill_dir.is_symlink():
        raw_target = os.readlink(skill_dir)
        target_path = (skill_dir.parent / raw_target) if not os.path.isabs(raw_target) else Path(raw_target)
        if not skill_dir.exists():
            errors.append(f"Skill directory symlink is broken: {skill_dir} -> {raw_target}")
            return errors, warnings
        if target_path.is_symlink():
            errors.append(f"Nested symlink detected on skill root: {skill_dir} -> {raw_target}")
        resolved_dir = skill_dir.resolve()
        if not (resolved_dir / "SKILL.md").is_file():
            errors.append(
                f"Skill symlink does not point directly to a folder containing SKILL.md: {skill_dir}"
            )
    else:
        resolved_dir = skill_dir.resolve()

    for root, dirs, files in os.walk(resolved_dir, followlinks=False):
        root_path = Path(root)
        for name in dirs + files:
            entry = root_path / name
            if not entry.is_symlink():
                continue
            raw_target = os.readlink(entry)
            rel = entry.relative_to(resolved_dir)
            if not entry.exists():
                errors.append(f"Broken symlink inside skill: {rel} -> {raw_target}")
                continue
            direct_target = (entry.parent / raw_target) if not os.path.isabs(raw_target) else Path(raw_target)
            if direct_target.is_symlink():
                errors.append(f"Nested symlink inside skill: {rel} -> {raw_target}")
            resolved_target = entry.resolve()
            try:
                resolved_target.relative_to(resolved_dir)
            except ValueError:
                errors.append(f"Symlink escapes skill root: {rel} -> {raw_target}")

    # Check references/ nesting depth (1 level deep recommended)
    refs_dir = resolved_dir / "references"
    if refs_dir.is_dir():
        for entry in refs_dir.iterdir():
            if entry.is_dir():
                warnings.append(
                    f"Nested subdirectory in references/ ({entry.name}); keep references/ 1 level deep."
                )

    return errors, warnings


def audit_skill(
    skill_dir: Path,
    max_lines: int,
    max_bytes: int,
    max_desc_chars: int,
) -> dict[str, Any]:
    """Audit a single skill directory and return structured results."""
    errors: list[str] = []
    warnings: list[str] = []

    sym_errors, sym_warnings = check_symlinks(skill_dir)
    errors.extend(sym_errors)
    warnings.extend(sym_warnings)

    skill_md = skill_dir / "SKILL.md"
    result: dict[str, Any] = {
        "folder": skill_dir.name,
        "path": str(skill_dir),
        "name": None,
        "lines": 0,
        "bytes": 0,
        "description_chars": 0,
        "metadata_tokens_est": 0,
        "body_tokens_est": 0,
        "has_negative_trigger": False,
        "status": "FAIL",
        "errors": errors,
        "warnings": warnings,
    }

    if not skill_md.is_file():
        errors.append("Missing SKILL.md file.")
        return result

    raw_bytes = skill_md.read_bytes()
    byte_count = len(raw_bytes)
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        errors.append(f"SKILL.md is not valid UTF-8: {exc}")
        return result

    line_count = len(text.splitlines())
    result["lines"] = line_count
    result["bytes"] = byte_count
    result["body_tokens_est"] = math.ceil(byte_count / 4)

    if line_count >= max_lines:
        errors.append(f"SKILL.md has {line_count} lines (limit: < {max_lines}).")
    elif line_count >= min(DEFAULT_WARN_LINES, max_lines):
        warnings.append(f"SKILL.md has {line_count} lines (recommended < {DEFAULT_WARN_LINES}).")

    if byte_count >= max_bytes:
        errors.append(f"SKILL.md is {byte_count} bytes (limit: < {max_bytes}).")
    elif byte_count >= min(DEFAULT_WARN_BYTES, max_bytes):
        warnings.append(f"SKILL.md is {byte_count} bytes (recommended < {DEFAULT_WARN_BYTES}).")

    fm, fm_err = parse_frontmatter(text)
    if fm_err or fm is None:
        errors.append(fm_err or "Invalid YAML frontmatter.")
        return result

    name = fm.get("name", "").strip()
    description = fm.get("description", "").strip()
    result["name"] = name or None
    result["description_chars"] = len(description)

    if not name:
        errors.append("Missing required frontmatter field: 'name'.")
    else:
        if len(name) > DEFAULT_MAX_NAME_CHARS:
            errors.append(f"Frontmatter 'name' is {len(name)} chars (limit: <= {DEFAULT_MAX_NAME_CHARS}).")
        if not NAME_RE.match(name):
            errors.append(
                f"Frontmatter 'name' ('{name}') must be lowercase alphanumeric with single hyphens."
            )
        if name != skill_dir.name:
            errors.append(
                f"Frontmatter 'name' ('{name}') does not match folder name ('{skill_dir.name}')."
            )

    if not description:
        errors.append("Missing required frontmatter field: 'description'.")
    else:
        if len(description) > max_desc_chars:
            errors.append(
                f"Frontmatter 'description' is {len(description)} chars (limit: <= {max_desc_chars})."
            )
        has_neg = bool(NEGATIVE_TRIGGER_RE.search(description))
        result["has_negative_trigger"] = has_neg
        if not has_neg:
            errors.append(
                "Frontmatter 'description' is missing an explicit negative trigger (e.g. \"Don't use for...\")."
            )

    extra_fields = sorted(set(fm.keys()) - ALLOWED_SPEC_FIELDS)
    if extra_fields:
        warnings.append(
            f"Non-standard frontmatter field(s) outside agentskills.io 6-field spec: {', '.join(extra_fields)}."
        )

    if HARDCODED_LOCAL_PATH_RE.search(text):
        warnings.append(
            "Hardcoded machine-specific user path detected in SKILL.md; use relative paths or $HOME for cloud portability."
        )

    # Estimate metadata tokens loaded into Antigravity's 20K customization budget
    meta_chars = len(name) + len(str(skill_md)) + len(description) + 20
    result["metadata_tokens_est"] = math.ceil(meta_chars / 4)

    result["status"] = "PASS" if not errors else "FAIL"
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit Agent Skills for Antigravity YAML frontmatter compliance, negative triggers, "
            "size/line limits, symlink hygiene, and 20,000-token customization budget usage."
        )
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".agents/skills",
        help="Path to a skill directory or parent skills directory (default: .agents/skills).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report.",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_MAX_LINES,
        help=f"Maximum allowed lines in SKILL.md (default: {DEFAULT_MAX_LINES}).",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=DEFAULT_MAX_BYTES,
        help=f"Maximum allowed byte size of SKILL.md (default: {DEFAULT_MAX_BYTES}).",
    )
    parser.add_argument(
        "--max-desc-chars",
        type=int,
        default=DEFAULT_MAX_DESC_CHARS,
        help=f"Maximum allowed chars in frontmatter description (default: {DEFAULT_MAX_DESC_CHARS}).",
    )
    parser.add_argument(
        "--budget-tokens",
        type=int,
        default=DEFAULT_BUDGET_TOKENS,
        help=f"Aggregate customization metadata token ceiling (default: {DEFAULT_BUDGET_TOKENS}).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.exists():
        msg = f"Target path does not exist: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "skills": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    skill_dirs = discover_skill_dirs(target)
    if not skill_dirs:
        msg = f"No skills found under: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "skills": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    results = [
        audit_skill(d, args.max_lines, args.max_bytes, args.max_desc_chars)
        for d in skill_dirs
    ]

    total_meta_tokens = sum(r["metadata_tokens_est"] for r in results)
    budget_pct = round((total_meta_tokens / args.budget_tokens) * 100, 2) if args.budget_tokens else 0.0
    global_errors: list[str] = []
    global_warnings: list[str] = []

    if total_meta_tokens > args.budget_tokens:
        global_errors.append(
            f"Aggregate metadata tokens ({total_meta_tokens}) exceed budget ({args.budget_tokens})."
        )
    elif total_meta_tokens >= int(args.budget_tokens * 0.8):
        global_warnings.append(
            f"Aggregate metadata tokens ({total_meta_tokens}) exceed 80% of budget ({args.budget_tokens})."
        )

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = len(results) - passed
    warn_count = sum(len(r["warnings"]) for r in results) + len(global_warnings)

    overall_fail = failed > 0 or bool(global_errors) or (args.strict and warn_count > 0)
    overall_status = "FAIL" if overall_fail else "PASS"

    report = {
        "status": overall_status,
        "target": str(target),
        "summary": {
            "total_skills": len(results),
            "passed": passed,
            "failed": failed,
            "warnings": warn_count,
            "aggregate_metadata_tokens_est": total_meta_tokens,
            "budget_tokens": args.budget_tokens,
            "budget_utilization_pct": budget_pct,
        },
        "global_errors": global_errors,
        "global_warnings": global_warnings,
        "skills": results,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Skill Budget Audit: {overall_status} ({passed}/{len(results)} passed)")
        print(
            f"Customization Budget: ~{total_meta_tokens:,} / {args.budget_tokens:,} tokens "
            f"({budget_pct:.2f}%)"
        )
        print("-" * 72)
        for r in results:
            print(
                f"[{r['status']}] {r['folder']} "
                f"(lines={r['lines']}, bytes={r['bytes']}, desc={r['description_chars']}c, "
                f"meta~{r['metadata_tokens_est']}t)"
            )
            for err in r["errors"]:
                print(f"  ERROR: {err}")
            for warn in r["warnings"]:
                print(f"  WARN:  {warn}")
        for err in global_errors:
            print(f"GLOBAL ERROR: {err}")
        for warn in global_warnings:
            print(f"GLOBAL WARN:  {warn}")

    return 1 if overall_fail else 0


if __name__ == "__main__":
    sys.exit(main())
