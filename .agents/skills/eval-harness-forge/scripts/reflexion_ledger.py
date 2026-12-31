#!/usr/bin/env python3
"""Deterministic Self-Evaluation & Reflexion Lesson Ledger for eval-harness-forge."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_ledger(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s:
            rows.append(json.loads(s))
    return rows


def save_ledger(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def lesson_fingerprint(trigger: str, rule: str) -> str:
    norm = f"{trigger.strip().lower()}||{rule.strip().lower()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:10]


def cmd_log_lesson(args: argparse.Namespace) -> int:
    path = Path(args.ledger)
    rows = load_ledger(path)
    fp = lesson_fingerprint(args.trigger, args.rule)
    now = utc_now()

    for r in rows:
        if r.get("kind") == "lesson" and r.get("fingerprint") == fp:
            r["hits"] = int(r.get("hits", 1)) + 1
            r["last_seen"] = now
            if args.mistake:
                r["mistake"] = args.mistake
            if args.root_cause:
                r["root_cause"] = args.root_cause
            save_ledger(path, rows)
            out = {"status": "updated", "id": r["id"], "hits": r["hits"], "graduation_ready": r["hits"] >= 2}
            print(json.dumps(out, indent=2) if args.json else f"Updated lesson {r['id']} (hits={r['hits']})")
            return 0

    lesson_num = sum(1 for r in rows if r.get("kind") == "lesson") + 1
    entry = {
        "kind": "lesson",
        "id": f"L-{lesson_num:03d}",
        "fingerprint": fp,
        "created_at": now,
        "last_seen": now,
        "hits": 1,
        "scope": args.scope,
        "target_skill": args.target_skill or "",
        "trigger": args.trigger.strip(),
        "mistake": args.mistake.strip(),
        "root_cause": args.root_cause.strip(),
        "rule": args.rule.strip(),
        "must_contain": args.must_contain or [],
        "must_not_contain": args.must_not_contain or [],
    }
    rows.append(entry)
    save_ledger(path, rows)
    out = {"status": "created", "id": entry["id"], "hits": 1, "graduation_ready": False}
    print(json.dumps(out, indent=2) if args.json else f"Logged lesson {entry['id']} -> {path}")
    return 0


def cmd_self_eval(args: argparse.Namespace) -> int:
    scores = {
        "verification": args.verification,
        "minimal_diff": args.minimal_diff,
        "efficiency": args.efficiency,
        "safety": args.safety,
        "alignment": args.alignment,
    }
    for k, v in scores.items():
        if v < 1 or v > 5:
            print(f"Error: score '{k}' must be 1..5 (got {v})", file=sys.stderr)
            return 2

    pct = round((sum(scores.values()) / 25.0) * 100.0, 1)
    weak_axes = [k for k, v in scores.items() if v <= 3]
    path = Path(args.ledger)
    rows = load_ledger(path)
    eval_num = sum(1 for r in rows if r.get("kind") == "self_eval") + 1
    entry = {
        "kind": "self_eval",
        "id": f"SE-{eval_num:03d}",
        "timestamp": utc_now(),
        "task": args.task.strip(),
        "scores": scores,
        "score_pct": pct,
        "weak_axes": weak_axes,
        "note": (args.note or "").strip(),
    }
    rows.append(entry)
    save_ledger(path, rows)
    if args.json:
        print(json.dumps(entry, indent=2))
    else:
        print(f"Self-Eval {entry['id']}: {pct}% (weak_axes={weak_axes or 'none'}) -> {path}")
    return 0


def cmd_propose_rules(args: argparse.Namespace) -> int:
    rows = load_ledger(Path(args.ledger))
    lessons = [r for r in rows if r.get("kind") == "lesson" and int(r.get("hits", 1)) >= args.min_hits]
    lessons.sort(key=lambda r: (-int(r.get("hits", 1)), r["id"]))
    proposals = [
        {
            "id": l["id"],
            "hits": l["hits"],
            "destination": f".agents/skills/{l['target_skill']}/SKILL.md" if l.get("target_skill") else "AGENTS.md / GEMINI.md",
            "proposed_rule": f"- [{l['id']}] When {l['trigger']}: {l['rule']}",
            "requires_user_approval": True,
        }
        for l in lessons
    ]
    report = {"status": "ok", "min_hits": args.min_hits, "proposal_count": len(proposals), "proposals": proposals}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Proposed Rules (hits >= {args.min_hits}, count={len(proposals)}, human approval required):")
        for p in proposals:
            print(f"  [{p['destination']}] (hits={p['hits']}) {p['proposed_rule']}")
    return 0


def cmd_export_to_eval(args: argparse.Namespace) -> int:
    rows = load_ledger(Path(args.ledger))
    lessons = [r for r in rows if r.get("kind") == "lesson"]
    cases: list[dict[str, Any]] = []
    for l in lessons:
        must_c = l.get("must_contain") or [l["rule"][:40]]
        must_not = l.get("must_not_contain") or ([l["mistake"][:40]] if l.get("mistake") else [])
        cases.append({
            "id": f"reg-{l['id'].lower()}",
            "tag": l.get("target_skill") or l.get("scope") or "reflexion",
            "input": l["trigger"],
            "must_contain": must_c,
            "must_not_contain": must_not,
        })
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases) + ("\n" if cases else ""), encoding="utf-8")
    res = {"status": "pass", "exported_cases": len(cases), "out": str(out_p)}
    print(json.dumps(res, indent=2) if args.json else f"Exported {len(cases)} regression eval cases -> {out_p}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="reflexion_ledger.py",
        description="Self-evaluation scorecard, mistake-to-rule ledger, human-gated rule proposals, and eval export.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_log = sub.add_parser("log-lesson", help="Log or increment a recurring mistake/correction lesson.")
    p_log.add_argument("ledger", help="Path to lessons.jsonl (e.g., .agents/lessons.jsonl).")
    p_log.add_argument("--trigger", required=True, help="Situation or task that triggered the mistake.")
    p_log.add_argument("--mistake", required=True, help="What went wrong or wasted effort.")
    p_log.add_argument("--root-cause", required=True, help="Underlying root cause.")
    p_log.add_argument("--rule", required=True, help="Concise 1-line preventive rule for future runs.")
    p_log.add_argument("--scope", choices=["repo", "skill", "global"], default="repo")
    p_log.add_argument("--target-skill", default="", help="Optional skill name if scope=skill.")
    p_log.add_argument("--must-contain", nargs="*", default=None, help="Optional expected substrings for eval export.")
    p_log.add_argument("--must-not-contain", nargs="*", default=None, help="Optional forbidden substrings for eval export.")
    p_log.add_argument("--json", action="store_true")

    p_se = sub.add_parser("self-eval", help="Record a 5-axis post-task self-evaluation scorecard (1..5 each).")
    p_se.add_argument("ledger", help="Path to lessons.jsonl.")
    p_se.add_argument("--task", required=True, help="Short description of the completed task.")
    p_se.add_argument("--verification", type=int, required=True, help="1-5: objective command/test proof.")
    p_se.add_argument("--minimal-diff", type=int, required=True, help="1-5: surgical scope without bloat.")
    p_se.add_argument("--efficiency", type=int, required=True, help="1-5: minimal tool/token overhead.")
    p_se.add_argument("--safety", type=int, required=True, help="1-5: security, validation & hygiene.")
    p_se.add_argument("--alignment", type=int, required=True, help="1-5: matched exact user intent.")
    p_se.add_argument("--note", default="", help="Optional reflection note.")
    p_se.add_argument("--json", action="store_true")

    p_prop = sub.add_parser("propose-rules", help="List recurring lessons ready for human-approved graduation.")
    p_prop.add_argument("ledger", help="Path to lessons.jsonl.")
    p_prop.add_argument("--min-hits", type=int, default=2, help="Minimum recurrence count (default: 2).")
    p_prop.add_argument("--json", action="store_true")

    p_exp = sub.add_parser("export-to-eval", help="Export logged lessons as run_eval.py JSONL regression cases.")
    p_exp.add_argument("ledger", help="Path to lessons.jsonl.")
    p_exp.add_argument("--out", required=True, help="Output JSONL path for regression cases.")
    p_exp.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "log-lesson":
        return cmd_log_lesson(args)
    if args.cmd == "self-eval":
        return cmd_self_eval(args)
    if args.cmd == "propose-rules":
        return cmd_propose_rules(args)
    if args.cmd == "export-to-eval":
        return cmd_export_to_eval(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
