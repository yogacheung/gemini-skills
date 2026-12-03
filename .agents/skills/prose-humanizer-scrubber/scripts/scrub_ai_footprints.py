#!/usr/bin/env python3
"""Detect and optionally scrub invisible Unicode AI footprints, em-dash density, and AI clichés."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ZERO_WIDTH_CHARS = ("\u200b", "\u200c", "\u200d", "\ufeff")
ZERO_WIDTH_RE = re.compile("[" + "".join(ZERO_WIDTH_CHARS) + "]")
NBSP_CHAR = "\u00a0"

CLICHE_TERMS = (
    "delve",
    "tapestry",
    "testament",
    "pivotal",
    "vibrant",
    "ever-evolving",
    "rapidly evolving",
    "game-changer",
    "game-changing",
    "seamless",
    "effortlessly",
    "leverage",
    "underscore",
    "linchpin",
    "cornerstone",
    "paradigm shift",
    "in conclusion",
    "in today's",
    "it's worth noting",
    "it is worth noting",
)
CLICHE_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(t) for t in CLICHE_TERMS) + r")\b",
    re.IGNORECASE,
)

# Protected inline spans that must never be modified or flagged for clichés/em-dashes
PROTECTED_INLINE_RE = re.compile(
    r"(`[^`\n]+`|\$\$[^$]+\$\$|\$[^$\n]+\$|https?://[^\s)>\]\"']+)"
)


def _mask_protected_inline(line: str) -> tuple[str, list[str]]:
    saved: list[str] = []

    def _repl(match: re.Match[str]) -> str:
        saved.append(match.group(0))
        return f"\x00PROT{len(saved) - 1}\x00"

    return PROTECTED_INLINE_RE.sub(_repl, line), saved


def _unmask_protected_inline(line: str, saved: list[str]) -> str:
    for idx, original in enumerate(saved):
        line = line.replace(f"\x00PROT{idx}\x00", original)
    return line


def process_markdown(
    text: str,
    fix: bool,
    max_em_dashes: int,
) -> tuple[str, dict[str, Any]]:
    lines = text.splitlines(keepends=True)
    out_lines: list[str] = []
    in_fence = False
    fence_marker = ""

    zero_width_count = 0
    nbsp_count = 0
    em_dash_count = 0
    cliche_hits: list[dict[str, Any]] = []
    unicode_hits: list[dict[str, Any]] = []

    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.lstrip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = ""
            out_lines.append(raw_line)
            continue

        if in_fence:
            out_lines.append(raw_line)
            continue

        masked, saved = _mask_protected_inline(raw_line)

        zw_found = len(ZERO_WIDTH_RE.findall(masked))
        nb_found = masked.count(NBSP_CHAR)
        if zw_found:
            zero_width_count += zw_found
            unicode_hits.append({"line": lineno, "type": "zero_width", "count": zw_found})
        if nb_found:
            nbsp_count += nb_found
            unicode_hits.append({"line": lineno, "type": "nbsp", "count": nb_found})

        em_dash_count += masked.count("\u2014")

        for match in CLICHE_RE.finditer(masked):
            cliche_hits.append({"line": lineno, "term": match.group(0)})

        if fix and (zw_found or nb_found):
            cleaned = ZERO_WIDTH_RE.sub("", masked).replace(NBSP_CHAR, " ")
            out_lines.append(_unmask_protected_inline(cleaned, saved))
        else:
            out_lines.append(raw_line)

    word_count = max(1, len(re.findall(r"\b\w+\b", text)))
    em_dash_per_1000 = round((em_dash_count / word_count) * 1000, 1)
    em_dash_warning = em_dash_count > max_em_dashes

    report = {
        "zero_width_chars": zero_width_count,
        "nbsp_chars": nbsp_count,
        "em_dash_count": em_dash_count,
        "em_dash_per_1000_words": em_dash_per_1000,
        "em_dash_excessive": em_dash_warning,
        "cliche_count": len(cliche_hits),
        "unicode_hits": unicode_hits,
        "cliche_hits": cliche_hits,
        "fixed": fix and (zero_width_count > 0 or nbsp_count > 0),
    }
    return "".join(out_lines), report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Detect and optionally strip invisible zero-width Unicode and non-breaking spaces, "
            "and flag em-dash/AI-cliché density while preserving code blocks, LaTeX math, and URLs."
        )
    )
    parser.add_argument("target", help="Path to a markdown or text file to inspect.")
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Strip invisible zero-width characters and NBSP outside protected spans.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output path when using --fix (default: overwrite target in place).",
    )
    parser.add_argument(
        "--max-em-dashes",
        type=int,
        default=3,
        help="Flag em-dash density when total em-dashes exceed this threshold (default: 3).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target = Path(args.target)

    if not target.is_file():
        msg = f"Target file not found: {target}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    original = target.read_text(encoding="utf-8")
    updated, stats = process_markdown(original, fix=args.fix, max_em_dashes=args.max_em_dashes)

    if args.fix:
        dest = Path(args.output) if args.output else target
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(updated, encoding="utf-8")

    has_issues = (
        (not args.fix and (stats["zero_width_chars"] > 0 or stats["nbsp_chars"] > 0))
        or stats["cliche_count"] > 0
        or stats["em_dash_excessive"]
    )
    status = "CLEAN" if not has_issues else "FINDINGS"
    payload = {
        "status": status,
        "target": str(target),
        **stats,
    }

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"AI Footprint Scrub [{status}]: {target} "
            f"(zero_width={stats['zero_width_chars']}, nbsp={stats['nbsp_chars']}, "
            f"em_dashes={stats['em_dash_count']}, cliches={stats['cliche_count']})"
        )
        if stats["fixed"]:
            dest_label = args.output or str(target)
            print(f"  Scrubbed invisible characters -> {dest_label}")
        if stats["em_dash_excessive"]:
            print(
                f"  WARN: High em-dash count ({stats['em_dash_count']} > {args.max_em_dashes}; "
                f"{stats['em_dash_per_1000_words']}/1k words)."
            )
        for hit in stats["cliche_hits"]:
            print(f"  line {hit['line']}: cliché '{hit['term']}'")

    return 0


if __name__ == "__main__":
    sys.exit(main())
