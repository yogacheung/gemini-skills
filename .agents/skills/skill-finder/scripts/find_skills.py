#!/usr/bin/env python3
"""Search local skill directories for useful, task-relevant, safe, and issue-free Agent Skills."""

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
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_-]{1,}")
HIDDEN_UNICODE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for", "from",
    "get", "how", "i", "in", "into", "is", "it", "me", "my", "need", "of", "on",
    "or", "our", "run", "skill", "skills", "that", "the", "this", "to", "use",
    "using", "want", "with", "you", "your",
}

BINARY_MAGIC_PREFIXES: tuple[tuple[bytes, str], ...] = (
    (b"\x7fELF", "ELF executable"),
    (b"\xcf\xfa\xed\xfe", "Mach-O 64-bit executable"),
    (b"\xfe\xed\xfa\xcf", "Mach-O 64-bit BE executable"),
    (b"\xce\xfa\xed\xfe", "Mach-O 32-bit executable"),
    (b"\xca\xfe\xba\xbe", "Mach-O universal/Java binary"),
    (b"MZ", "PE/DOS executable"),
    (b"PK\x03\x04", "ZIP/JAR/Wheel archive"),
    (b"\x1f\x8b\x08", "GZIP archive"),
)
ALLOWED_ASSET_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".pdf"}
TEXT_SCAN_EXTS = {
    ".md", ".txt", ".py", ".sh", ".bash", ".zsh", ".js", ".ts", ".json", ".yaml", ".yml",
}

UNSAFE_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "PIPE_TO_SHELL",
        re.compile(r"\b(?:curl|wget)\b[^|\n]{0,200}\|\s*(?:sudo\s+)?(?:ba|z|da)?sh\b", re.IGNORECASE),
        "Remote download piped directly into a shell.",
    ),
    (
        "BASE64_DECODE_EXEC",
        re.compile(
            r"\bbase64\s+(?:-d|--decode)\b[^|\n]{0,160}\|\s*(?:(?:ba|z|da)?sh|python3?|perl|ruby|node)\b",
            re.IGNORECASE,
        ),
        "Base64-decoded payload piped into an interpreter.",
    ),
    (
        "CREDENTIAL_PATH_ACCESS",
        re.compile(
            r"(?:~|\$HOME|/Users/[^/\s]+|/home/[^/\s]+)/\.(?:ssh|aws|gnupg|kube|gemini/oauth_creds\.json)",
            re.IGNORECASE,
        ),
        "Reference to sensitive local credential directory.",
    ),
    (
        "ENV_DUMP",
        re.compile(
            r"\b(?:" + r"print" + r"en" + r"v|" + r"en" + r"v\s*\||" + r"os\." + r"environ\b|dict\s*\(\s*" + r"os\." + r"environ\s*\))"
        ),
        "Environment dump or full environment table access.",
    ),
    (
        "DYNAMIC_EVAL",
        re.compile(r"(?<![.\w])(?:ev" + r"al|ex" + r"ec)\s*\("),
        "Dynamic code evaluation call detected.",
    ),
]

MAX_LINES = 500
MAX_BYTES = 24_576
MAX_DESC_CHARS = 1_024
MAX_NAME_CHARS = 64


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "Missing opening '---' YAML frontmatter."
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "Missing closing '---' YAML frontmatter."

    data: dict[str, str] = {}
    fm_lines = lines[1:end_idx]
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or ":" not in raw:
            i += 1
            continue
        key, rest = raw.split(":", 1)
        key, val = key.strip(), rest.strip()
        if val in (">", "|", ">-", "|-"):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or fm_lines[i].strip() == ""):
                block.append(fm_lines[i].strip())
                i += 1
            data[key] = (" " if val.startswith(">") else "\n").join(b for b in block if b).strip()
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        data[key] = val
        i += 1
    return data, None


def tokenize(text: str) -> list[str]:
    raw_tokens = TOKEN_RE.findall(text.lower())
    out: list[str] = []
    for tok in raw_tokens:
        for sub in re.split(r"[-_]", tok):
            if len(sub) >= 2 and sub not in STOPWORDS:
                out.append(sub)
        if ("-" in tok or "_" in tok) and tok not in STOPWORDS:
            out.append(tok)
    return out


def split_description(desc: str) -> tuple[str, str]:
    match = NEGATIVE_TRIGGER_RE.search(desc)
    if not match:
        return desc, ""
    return desc[: match.start()].strip(), desc[match.start() :].strip()


def discover_skill_dirs(roots: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    found: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        if (root / "SKILL.md").is_file():
            resolved = root.resolve()
            if resolved not in seen:
                seen.add(resolved)
                found.append(root)
            continue
        if not root.is_dir():
            continue
        for entry in sorted(root.iterdir(), key=lambda p: p.name):
            if entry.name.startswith("."):
                continue
            if (entry.is_dir() or entry.is_symlink()) and (entry / "SKILL.md").is_file():
                resolved = entry.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    found.append(entry)
    return found


def check_skill_safety_and_spec(skill_dir: Path) -> tuple[dict[str, Any], list[str], list[str]]:
    """Inspect a skill for spec compliance and static security hygiene."""
    spec_issues: list[str] = []
    security_issues: list[str] = []
    resolved_root = skill_dir.resolve()
    self_script = Path(__file__).resolve()

    skill_md = skill_dir / "SKILL.md"
    raw_bytes = skill_md.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        spec_issues.append("SKILL.md is not valid UTF-8.")
        return {"name": skill_dir.name, "description": "", "body": "", "meta_tokens_est": 0}, spec_issues, security_issues

    lines = text.splitlines()
    if len(lines) >= MAX_LINES:
        spec_issues.append(f"SKILL.md has {len(lines)} lines (limit < {MAX_LINES}).")
    if len(raw_bytes) >= MAX_BYTES:
        spec_issues.append(f"SKILL.md is {len(raw_bytes)} bytes (limit < {MAX_BYTES}).")

    fm, fm_err = parse_frontmatter(text)
    name = ""
    description = ""
    if fm_err or fm is None:
        spec_issues.append(fm_err or "Invalid YAML frontmatter.")
    else:
        name = fm.get("name", "").strip()
        description = fm.get("description", "").strip()
        if not name or len(name) > MAX_NAME_CHARS or not NAME_RE.match(name) or name != skill_dir.name:
            spec_issues.append(f"Invalid or mismatched frontmatter name ('{name}').")
        if not description or len(description) > MAX_DESC_CHARS:
            spec_issues.append("Missing or oversized frontmatter description.")
        elif not NEGATIVE_TRIGGER_RE.search(description):
            spec_issues.append("Description is missing an explicit negative trigger.")

    # Walk skill directory for security & filesystem hygiene
    for walk_root, dirs, files in os.walk(resolved_root, followlinks=False):
        wpath = Path(walk_root)
        for dname in list(dirs):
            if dname == "__pycache__":
                dirs.remove(dname)
                continue
            dpath = wpath / dname
            if dname.startswith("."):
                security_issues.append(f"Hidden directory: {dpath.relative_to(resolved_root)}")
            if dpath.is_symlink():
                if not dpath.exists():
                    security_issues.append(f"Broken directory symlink: {dpath.relative_to(resolved_root)}")
                else:
                    try:
                        dpath.resolve().relative_to(resolved_root)
                    except ValueError:
                        security_issues.append(f"Escaping directory symlink: {dpath.relative_to(resolved_root)}")

        for fname in sorted(files):
            fpath = wpath / fname
            rel = str(fpath.relative_to(resolved_root))
            if fname.startswith("."):
                security_issues.append(f"Hidden dotfile: {rel}")
            if fpath.is_symlink():
                if not fpath.exists():
                    security_issues.append(f"Broken symlink: {rel}")
                    continue
                try:
                    fpath.resolve().relative_to(resolved_root)
                except ValueError:
                    security_issues.append(f"Escaping symlink: {rel}")
                    continue

            try:
                fbytes = fpath.read_bytes()
            except OSError:
                security_issues.append(f"Unreadable file: {rel}")
                continue

            sample = fbytes[:4096]
            ext = fpath.suffix.lower()
            is_bin = False
            for magic, label in BINARY_MAGIC_PREFIXES:
                if sample.startswith(magic) and ext not in ALLOWED_ASSET_EXTS:
                    security_issues.append(f"Binary blob ({label}): {rel}")
                    is_bin = True
                    break
            if not is_bin and b"\x00" in sample and ext not in ALLOWED_ASSET_EXTS:
                security_issues.append(f"Binary NUL bytes: {rel}")
                is_bin = True
            if is_bin or (ext not in TEXT_SCAN_EXTS and fpath.name != "SKILL.md"):
                continue

            try:
                ftext = fbytes.decode("utf-8")
            except UnicodeDecodeError:
                continue

            is_detector = fpath.resolve() == self_script or fpath.name == "vet_skill.py"
            for lineno, line in enumerate(ftext.splitlines(), start=1):
                if HIDDEN_UNICODE_RE.search(line):
                    security_issues.append(f"Hidden Unicode in {rel}:{lineno}")
                if is_detector:
                    continue
                for rule_id, pat, _ in UNSAFE_PATTERNS:
                    if pat.search(line):
                        security_issues.append(f"{rule_id} in {rel}:{lineno}")

    meta_tokens = math.ceil((len(name or skill_dir.name) + len(str(skill_md)) + len(description) + 20) / 4)
    has_scripts = (skill_dir / "scripts").is_dir() and any((skill_dir / "scripts").iterdir())
    info = {
        "name": name or skill_dir.name,
        "path": str(skill_dir),
        "description": description,
        "body": text,
        "lines": len(lines),
        "bytes": len(raw_bytes),
        "meta_tokens_est": meta_tokens,
        "has_scripts": has_scripts,
    }
    return info, spec_issues, security_issues


def score_skill(query_tokens: list[str], info: dict[str, Any]) -> tuple[float, list[str], bool]:
    if not query_tokens:
        return 1.0, [], False

    pos_desc, neg_desc = split_description(info["description"])
    name_tokens = set(tokenize(info["name"]))
    pos_tokens = set(tokenize(pos_desc))
    neg_tokens = set(tokenize(neg_desc))
    body_tokens = set(tokenize(info["body"][:4000]))

    score = 0.0
    matched: list[str] = []
    neg_hits = 0
    unique_q = list(dict.fromkeys(query_tokens))

    for qt in unique_q:
        if qt in name_tokens:
            score += 3.0
            matched.append(qt)
        elif any(nt.startswith(qt) or qt.startswith(nt) for nt in name_tokens if len(nt) >= 3):
            score += 1.5
            matched.append(qt)

        if qt in pos_tokens:
            score += 2.0
            if qt not in matched:
                matched.append(qt)
        elif any(pt.startswith(qt) or qt.startswith(pt) for pt in pos_tokens if len(pt) >= 4):
            score += 1.0
            if qt not in matched:
                matched.append(qt)
        elif qt in body_tokens:
            score += 0.4
            if qt not in matched:
                matched.append(qt)

        if qt in neg_tokens and qt not in name_tokens and qt not in pos_tokens:
            score -= 2.5
            neg_hits += 1

    if info.get("has_scripts") and score > 0:
        score += 0.25  # Slight boost for skills backed by deterministic scripts

    norm_score = round(score / max(1, len(unique_q)), 3)
    neg_conflict = neg_hits > 0 and norm_score <= 0.3
    return norm_score, matched, neg_conflict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Search local skill directories to find useful, task-relevant, spec-compliant, "
            "and security-vetted Agent Skills."
        )
    )
    parser.add_argument(
        "--query",
        "-q",
        default="",
        help="Task description or keywords to match against available skills.",
    )
    parser.add_argument(
        "--roots",
        nargs="+",
        default=[".agents/skills"],
        help="One or more skill directories to search (default: .agents/skills).",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Maximum number of matching skills to display (default: 5).",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=0.2,
        help="Minimum relevance score threshold (default: 0.2).",
    )
    parser.add_argument(
        "--list-all",
        action="store_true",
        help="List all safe, issue-free skills without requiring --query.",
    )
    parser.add_argument(
        "--include-unsafe",
        action="store_true",
        help="Include skills with spec or security issues instead of filtering them out.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON results.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.list_all and not args.query.strip():
        parser.error("Provide --query '<task description>' or --list-all.")

    roots = [Path(r) for r in args.roots]
    skill_dirs = discover_skill_dirs(roots)
    if not skill_dirs:
        msg = f"No skills found under roots: {', '.join(args.roots)}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "matches": [], "rejected": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    query_tokens = [] if args.list_all else tokenize(args.query)
    matches: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for sdir in skill_dirs:
        info, spec_issues, sec_issues = check_skill_safety_and_spec(sdir)
        safe = not spec_issues and not sec_issues
        score, matched_terms, neg_conflict = score_skill(query_tokens, info)

        entry = {
            "name": info["name"],
            "trigger": f"/{info['name']}",
            "path": info["path"],
            "score": score,
            "matched_terms": matched_terms,
            "meta_tokens_est": info["meta_tokens_est"],
            "has_scripts": info["has_scripts"],
            "safe": safe,
            "spec_issues": spec_issues,
            "security_issues": sec_issues,
            "negative_trigger_conflict": neg_conflict,
            "description": info["description"],
        }

        if not safe and not args.include_unsafe:
            rejected.append(
                {
                    "name": info["name"],
                    "reason": "failed_safety_or_spec",
                    "spec_issues": spec_issues,
                    "security_issues": sec_issues,
                }
            )
            continue

        if not args.list_all and neg_conflict:
            rejected.append({"name": info["name"], "reason": "negative_trigger_conflict"})
            continue

        if args.list_all or score >= args.min_score:
            matches.append(entry)

    matches.sort(key=lambda m: (-m["score"], m["meta_tokens_est"], m["name"]))
    top_matches = matches if args.list_all else matches[: args.top]

    payload = {
        "status": "PASS",
        "query": args.query,
        "roots": args.roots,
        "scanned_count": len(skill_dirs),
        "match_count": len(top_matches),
        "rejected_count": len(rejected),
        "matches": top_matches,
        "rejected": rejected,
    }

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        header = f"Skill Finder: {len(top_matches)} safe match(es) from {len(skill_dirs)} scanned"
        if args.query:
            header += f" for query: {args.query!r}"
        print(header)
        print("-" * 82)
        if not top_matches:
            print("  No local skill matched. Consider searching the Agent Marketplace or creating one with /skill-author.")
        for m in top_matches:
            badge = "SAFE" if m["safe"] else "UNSAFE"
            script_tag = " [script]" if m["has_scripts"] else ""
            short_desc = m["description"][:96] + ("..." if len(m["description"]) > 96 else "")
            print(
                f"  {m['trigger']:<30} score={m['score']:<5} ~{m['meta_tokens_est']:>3}t [{badge}]{script_tag}"
            )
            print(f"    {short_desc}")
        if rejected:
            print("-" * 82)
            print(f"Filtered out ({len(rejected)}):")
            for r in rejected:
                detail = ", ".join(r.get("security_issues", []) + r.get("spec_issues", [])) or r["reason"]
                print(f"  - {r['name']}: {detail}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
