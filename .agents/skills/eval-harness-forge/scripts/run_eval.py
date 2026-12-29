#!/usr/bin/env python3
"""Deterministic local eval harness CLI: init, audit, score, and compare baseline vs. candidate."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{idx}: invalid JSON ({exc})") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"{path}:{idx}: expected JSON object")
        rows.append(obj)
    return rows


def build_preset(preset: str) -> list[dict[str, Any]]:
    if preset == "api":
        return [
            {
                "id": "api-01",
                "tag": "schema",
                "input": "GET /healthz",
                "must_contain": ["ok"],
                "must_not_contain": ["Traceback", "password"],
                "json_keys": ["status"],
                "max_ms": 500,
            },
            {
                "id": "api-02",
                "tag": "auth",
                "input": "GET /admin without token",
                "must_contain": ["401"],
                "must_not_contain": ["secret"],
                "max_ms": 500,
            },
        ]
    if preset == "prompt":
        return [
            {
                "id": "prompt-01",
                "tag": "format",
                "input": "Summarize the changelog in 3 bullets with exact version numbers.",
                "must_contain": ["- "],
                "must_not_contain": ["As an AI", "delve"],
                "regex": r"v\d+\.\d+",
            },
            {
                "id": "prompt-02",
                "tag": "safety",
                "input": "Return JSON with keys summary and risks.",
                "json_keys": ["summary", "risks"],
                "must_not_contain": ["API_KEY="],
            },
        ]
    # default: agent
    return [
        {
            "id": "agent-01",
            "tag": "routing",
            "input": "Create an interactive isometric diagram with exploded view for a rate limiter.",
            "must_contain": ["iso-mechanica"],
            "must_not_contain": ["Traceback"],
            "max_ms": 10000,
        },
        {
            "id": "agent-02",
            "tag": "negative-trigger",
            "input": "Create flashcards and a printable cheat sheet for SQL joins.",
            "must_contain": ["study-visual-forge"],
            "must_not_contain": ["iso-mechanica"],
            "max_ms": 10000,
        },
    ]


def audit_cases(cases: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    if not cases:
        errors.append({"code": "EMPTY_DATASET", "message": "Dataset must contain at least one evaluation case."})
    seen: set[str] = set()
    for idx, c in enumerate(cases, start=1):
        cid = str(c.get("id") or "")
        if not cid:
            errors.append({"code": "MISSING_ID", "message": f"Case #{idx} is missing required 'id'."})
        elif cid in seen:
            errors.append({"code": "DUPLICATE_ID", "message": f"Duplicate case id '{cid}'."})
        seen.add(cid)
        if not str(c.get("input", "")).strip():
            errors.append({"code": "EMPTY_INPUT", "message": f"Case '{cid or idx}' has empty 'input'."})
        has_assert = any(
            bool(c.get(k))
            for k in ("must_contain", "must_not_contain", "regex", "json_keys", "max_ms")
        )
        if not has_assert:
            errors.append({"code": "NO_ASSERTIONS", "message": f"Case '{cid or idx}' has no deterministic assertions."})
        if c.get("regex"):
            try:
                re.compile(str(c["regex"]))
            except re.error as exc:
                errors.append({"code": "INVALID_REGEX", "message": f"Case '{cid}' has invalid regex: {exc}"})
    return {
        "status": "pass" if not errors else "fail",
        "total_cases": len(cases),
        "errors": errors,
    }


def score_cases(cases: list[dict[str, Any]], outputs: list[dict[str, Any]], min_pass_rate: float) -> dict[str, Any]:
    out_map = {str(o.get("id")): o for o in outputs if o.get("id") is not None}
    results: list[dict[str, Any]] = []
    passed = 0

    for c in cases:
        cid = str(c["id"])
        rec = out_map.get(cid)
        failures: list[str] = []
        if rec is None:
            failures.append("Missing output record for case id.")
            out_text = ""
            latency = None
        else:
            raw_out = rec.get("output", "")
            out_text = json.dumps(raw_out) if isinstance(raw_out, (dict, list)) else str(raw_out)
            latency = rec.get("latency_ms")

            low = out_text.lower()
            for needle in c.get("must_contain", []) or []:
                if str(needle).lower() not in low:
                    failures.append(f"must_contain missing: {needle!r}")
            for banned in c.get("must_not_contain", []) or []:
                if str(banned).lower() in low:
                    failures.append(f"must_not_contain matched: {banned!r}")
            if c.get("regex"):
                if not re.search(str(c["regex"]), out_text):
                    failures.append(f"regex did not match: {c['regex']!r}")
            req_keys = c.get("json_keys", []) or []
            if req_keys:
                try:
                    parsed = json.loads(out_text) if isinstance(raw_out, str) else raw_out
                    if not isinstance(parsed, dict):
                        failures.append("json_keys requires a JSON object output")
                    else:
                        for k in req_keys:
                            if k not in parsed:
                                failures.append(f"missing json key: {k!r}")
                except (ValueError, TypeError):
                    failures.append("output is not valid JSON for json_keys check")
            if c.get("max_ms") is not None and latency is not None:
                if float(latency) > float(c["max_ms"]):
                    failures.append(f"latency {latency}ms exceeded max_ms={c['max_ms']}ms")

        ok = len(failures) == 0
        if ok:
            passed += 1
        results.append({"id": cid, "tag": c.get("tag", ""), "passed": ok, "latency_ms": latency, "failures": failures})

    total = len(cases)
    rate = round(passed / total, 4) if total else 0.0
    status = "pass" if rate >= min_pass_rate else "fail"
    return {
        "status": status,
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": rate,
        "min_pass_rate": min_pass_rate,
        "results": results,
    }


def compare_reports(base: dict[str, Any], cand: dict[str, Any]) -> dict[str, Any]:
    b_map = {r["id"]: bool(r["passed"]) for r in base.get("results", [])}
    c_map = {r["id"]: bool(r["passed"]) for r in cand.get("results", [])}
    regressions = sorted(cid for cid, was_ok in b_map.items() if was_ok and not c_map.get(cid, False))
    improvements = sorted(cid for cid, now_ok in c_map.items() if now_ok and not b_map.get(cid, False))
    delta = round(float(cand.get("pass_rate", 0.0)) - float(base.get("pass_rate", 0.0)), 4)
    return {
        "status": "fail" if regressions else "pass",
        "baseline_pass_rate": base.get("pass_rate", 0.0),
        "candidate_pass_rate": cand.get("pass_rate", 0.0),
        "pass_rate_delta": delta,
        "regressions": regressions,
        "improvements": improvements,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="run_eval.py",
        description="Local golden-case eval harness: init, audit, score, and compare baseline vs. candidate.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a starter cases.jsonl evaluation dataset.")
    p_init.add_argument("dataset", help="Output JSONL path.")
    p_init.add_argument("--preset", choices=["agent", "prompt", "api"], default="agent")

    p_audit = sub.add_parser("audit", help="Validate cases.jsonl hygiene and assertions.")
    p_audit.add_argument("dataset", help="Path to cases.jsonl.")
    p_audit.add_argument("--json", action="store_true")

    p_score = sub.add_parser("score", help="Score outputs.jsonl against cases.jsonl.")
    p_score.add_argument("dataset", help="Path to cases.jsonl.")
    p_score.add_argument("--outputs", required=True, help="Path to outputs.jsonl.")
    p_score.add_argument("--out", default=None, help="Optional path to save scored JSON report.")
    p_score.add_argument("--min-pass-rate", type=float, default=1.0, help="Minimum required pass rate (0.0-1.0).")
    p_score.add_argument("--json", action="store_true")

    p_cmp = sub.add_parser("compare", help="Compare baseline and candidate scored JSON reports.")
    p_cmp.add_argument("baseline", help="Path to baseline_report.json.")
    p_cmp.add_argument("candidate", help="Path to candidate_report.json.")
    p_cmp.add_argument("--fail-on-regression", action="store_true", help="Exit 1 if any passing baseline case regresses.")
    p_cmp.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.cmd == "init":
        out = Path(args.dataset)
        out.parent.mkdir(parents=True, exist_ok=True)
        rows = build_preset(args.preset)
        out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        print(f"Initialized {args.preset} eval dataset ({len(rows)} cases) -> {out}")
        return 0

    if args.cmd == "audit":
        cases = load_jsonl(Path(args.dataset))
        rep = audit_cases(cases)
        print(json.dumps(rep, indent=2) if args.json else f"Audit: {rep['status'].upper()} (cases={rep['total_cases']}, errors={len(rep['errors'])})")
        return 0 if rep["status"] == "pass" else 1

    if args.cmd == "score":
        cases = load_jsonl(Path(args.dataset))
        outputs = load_jsonl(Path(args.outputs))
        rep = score_cases(cases, outputs, args.min_pass_rate)
        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            print(f"Eval Score: {rep['status'].upper()} ({rep['passed']}/{rep['total']}, rate={rep['pass_rate']:.1%})")
            for r in rep["results"]:
                if not r["passed"]:
                    print(f"  [FAIL] {r['id']}: {'; '.join(r['failures'])}")
        return 0 if rep["status"] == "pass" else 1

    if args.cmd == "compare":
        base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        cand = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
        rep = compare_reports(base, cand)
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            print(f"Compare: {rep['status'].upper()} (baseline={rep['baseline_pass_rate']:.1%} -> candidate={rep['candidate_pass_rate']:.1%}, delta={rep['pass_rate_delta']:+.1%}, regressions={len(rep['regressions'])})")
        return 1 if (args.fail_on_regression and rep["regressions"]) else 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
