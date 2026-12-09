#!/usr/bin/env python3
"""Manage a Digital Employee Workforce: intake assessment, headcount sizing, task learning, position-skill export, and HTML Command Center rendering."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "resources" / "command_center_template.html"
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

STAGE_ROSTERS: dict[str, list[dict[str, Any]]] = {
    "solo": [
        {
            "id": "EMP-01",
            "title": "Chief of Staff",
            "department": "operations",
            "duties": ["Company intake & daily standup pulse", "Backlog prioritization tied to North Star KPI", "Executive summary"],
            "worktree": "../wt-chief-ops",
            "approval_gate": "Human approval before external comms or budget spend",
        },
        {
            "id": "EMP-02",
            "title": "Builder & Delivery Specialist",
            "department": "engineering",
            "duties": ["Implement top backlog deliverable", "Write automated tests & docs", "Prepare review packet"],
            "worktree": "../wt-builder",
            "approval_gate": "Human merge & deploy gate",
        },
        {
            "id": "EMP-03",
            "title": "QA & Risk Verifier",
            "department": "qa",
            "duties": ["Verify deliverables against acceptance criteria", "Run regression & security checks", "Log defects"],
            "worktree": "../wt-qa",
            "approval_gate": "Read-only verification; escalates P0/P1 blockers",
        },
    ],
    "early": [
        {
            "id": "EMP-01",
            "title": "Chief of Staff",
            "department": "operations",
            "duties": ["Daily intake & KPI pulse", "Proactive ROI task generation", "Cross-role routing"],
            "worktree": "../wt-chief-ops",
            "approval_gate": "Human sign-off on priority shifts",
        },
        {
            "id": "EMP-02",
            "title": "Feature & Systems Engineer",
            "department": "engineering",
            "duties": ["Ship prioritized features", "Maintain unit/integration tests", "Fix regressions"],
            "worktree": "../wt-engineer",
            "approval_gate": "Human PR merge & production deploy",
        },
        {
            "id": "EMP-03",
            "title": "QA & Release Verifier",
            "department": "qa",
            "duties": ["End-to-end verification", "Bug reproduction & regression checks", "Release readiness sign-off"],
            "worktree": "../wt-qa",
            "approval_gate": "Verification sign-off before release",
        },
        {
            "id": "EMP-04",
            "title": "Growth & Market Research Ops",
            "department": "growth",
            "duties": ["Competitor & market tracking", "Customer onboarding & conversion analysis", "Weekly growth briefs"],
            "worktree": "../wt-growth",
            "approval_gate": "Human approval before public posts or outreach",
        },
        {
            "id": "EMP-05",
            "title": "Customer Support & Docs Ops",
            "department": "support",
            "duties": ["Triage recurring user questions", "Maintain FAQs & onboarding docs", "Surface product friction"],
            "worktree": "../wt-support",
            "approval_gate": "Human review on customer-facing replies",
        },
    ],
    "scaling": [
        {
            "id": "EMP-01",
            "title": "Chief of Staff",
            "department": "operations",
            "duties": ["Executive KPI pulse", "Cross-department task routing", "Bottleneck escalation"],
            "worktree": "../wt-chief-ops",
            "approval_gate": "Executive approval on roadmap changes",
        },
        {
            "id": "EMP-02",
            "title": "Lead Delivery Engineer",
            "department": "engineering",
            "duties": ["Core feature delivery", "Architecture & performance fixes", "Automated test coverage"],
            "worktree": "../wt-engineer",
            "approval_gate": "Human PR & deploy approval",
        },
        {
            "id": "EMP-03",
            "title": "QA & E2E Verifier",
            "department": "qa",
            "duties": ["Browser & API regression verification", "Release gate checklist", "Flake triage"],
            "worktree": "../wt-qa",
            "approval_gate": "Blocks release on P0/P1 regressions",
        },
        {
            "id": "EMP-04",
            "title": "Security & Compliance Auditor",
            "department": "security",
            "duties": ["Diff & dependency security review", "Skill/plugin vetting", "Access & data compliance checks"],
            "worktree": "../wt-security",
            "approval_gate": "Mandatory sign-off on auth/infra/skill changes",
        },
        {
            "id": "EMP-05",
            "title": "Growth & Research Ops",
            "department": "growth",
            "duties": ["ICP & competitor intelligence", "Funnel conversion experiments", "Content briefs"],
            "worktree": "../wt-growth",
            "approval_gate": "Human approval before publishing",
        },
        {
            "id": "EMP-06",
            "title": "Customer & Finance Ops",
            "department": "finance",
            "duties": ["Support triage & churn signals", "KPI/revenue reporting", "SOP & documentation updates"],
            "worktree": "../wt-ops",
            "approval_gate": "Human approval on any billing or contract action",
        },
    ],
}


def _now_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def load_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Workforce state JSON not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "company" not in data:
        raise ValueError("Invalid workforce state JSON.")
    return data


def save_state(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def compute_assessment(data: dict[str, Any]) -> dict[str, Any]:
    c = data.get("company") or {}
    missing: list[dict[str, str]] = []
    checks = [
        ("offer", 15, "What exact product or service does the company offer, and what is your pricing model?"),
        ("icp", 10, "Who is your Ideal Customer Profile (ICP) and main acquisition channel?"),
        ("north_star_kpi", 8, "What is your single 90-day North Star KPI?"),
        ("daily_operations", 20, "Walk through your recurring morning, afternoon, and weekly business operations."),
        ("bottlenecks", 15, "Which repetitive tasks consume >30 minutes/day or frequently slip?"),
        ("guardrails", 10, "Which actions must always require human approval (deploys, billing, external emails)?"),
    ]
    for field, min_len, question in checks:
        val = str(c.get(field) or "").strip()
        if len(val) < min_len:
            missing.append({"field": field, "question": question})

    stage = str(c.get("stage") or "early").strip().lower()
    if stage not in STAGE_ROSTERS:
        stage = "early"
    recommended = STAGE_ROSTERS[stage]
    return {
        "stage": stage,
        "recommended_headcount": len(recommended),
        "recommended_roles": [r["title"] for r in recommended],
        "current_headcount": len(data.get("employees", [])),
        "missing_info_count": len(missing),
        "follow_up_questions": missing,
    }


def cmd_init(args: argparse.Namespace) -> int:
    stage = args.stage.lower()
    roster = [dict(r) for r in STAGE_ROSTERS[stage]]
    state: dict[str, Any] = {
        "company": {
            "name": args.company,
            "industry": args.industry,
            "stage": stage,
            "offer": args.offer or "",
            "icp": args.icp or "",
            "north_star_kpi": args.kpi or "",
            "daily_operations": args.daily_ops or "",
            "bottlenecks": args.bottlenecks or "",
            "guardrails": args.guardrails or "Human approval required for production deploys, billing changes, and external customer communications.",
        },
        "employees": roster,
        "tasks": [
            {
                "id": "T-01",
                "title": "Complete company context & recurring daily operations intake",
                "owner": roster[0]["id"],
                "pillar": "Operations",
                "priority": "P0",
                "status": "in_progress",
                "outcome": "",
                "lesson": "",
            },
            {
                "id": "T-02",
                "title": f"Audit top bottleneck blocking KPI: {args.kpi or '90-day North Star'}",
                "owner": roster[1]["id"],
                "pillar": "Delivery",
                "priority": "P1",
                "status": "backlog",
                "outcome": "",
                "lesson": "",
            },
        ],
        "learnings": [],
        "position_skills": [],
        "audit_log": [
            {"ts": _now_ts(), "message": f"Initialized workforce for '{args.company}' ({stage} stage, {len(roster)} digital employees)."}
        ],
    }
    state["assessment"] = compute_assessment(state)
    path = Path(args.state_file)
    save_state(path, state)
    out = {
        "status": "PASS",
        "path": str(path),
        "company": args.company,
        "employees": len(roster),
        "missing_info_count": state["assessment"]["missing_info_count"],
    }
    print(json.dumps(out, indent=2) if args.json else f"Initialized workforce: {path} ({len(roster)} employees, {out['missing_info_count']} intake gaps)")
    return 0


def cmd_assess(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    assessment = compute_assessment(state)
    state["assessment"] = assessment
    save_state(path, state)
    if args.json:
        print(json.dumps({"status": "PASS", **assessment}, indent=2))
    else:
        print(f"Workforce Assessment ({state['company'].get('name')})")
        print(f"  Stage:                 {assessment['stage']}")
        print(f"  Headcount:             current={assessment['current_headcount']} / recommended={assessment['recommended_headcount']}")
        print(f"  Recommended Positions: {', '.join(assessment['recommended_roles'])}")
        print(f"  Missing Info Gaps:     {assessment['missing_info_count']}")
        for idx, item in enumerate(assessment["follow_up_questions"], start=1):
            print(f"    {idx}. [{item['field']}] {item['question']}")
    return 0


def cmd_hire(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    emps = state.setdefault("employees", [])
    emp_id = f"EMP-{len(emps) + 1:02d}"
    duties = [d.strip() for d in args.duties.split(",") if d.strip()]
    emp = {
        "id": emp_id,
        "title": args.title,
        "department": args.department,
        "duties": duties,
        "worktree": args.worktree or f"../wt-{emp_id.lower()}",
        "approval_gate": args.approval_gate,
    }
    emps.append(emp)
    state.setdefault("audit_log", []).insert(0, {"ts": _now_ts(), "message": f"Hired {emp_id}: {args.title} ({args.department})."})
    save_state(path, state)
    res = {"status": "PASS", "employee": emp, "total_employees": len(emps)}
    print(json.dumps(res, indent=2) if args.json else f"Hired {emp_id}: {args.title}")
    return 0


def cmd_add_task(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    emp_ids = {e["id"] for e in state.get("employees", [])}
    if args.owner not in emp_ids:
        raise ValueError(f"Unknown employee owner '{args.owner}'. Known: {', '.join(sorted(emp_ids))}")
    tasks = state.setdefault("tasks", [])
    tid = f"T-{len(tasks) + 1:02d}"
    task = {
        "id": tid,
        "title": args.title,
        "owner": args.owner,
        "pillar": args.pillar,
        "priority": args.priority,
        "status": "backlog",
        "outcome": "",
        "lesson": "",
    }
    tasks.append(task)
    state.setdefault("audit_log", []).insert(0, {"ts": _now_ts(), "message": f"Assigned {tid} to {args.owner}: {args.title}"})
    save_state(path, state)
    res = {"status": "PASS", "task": task}
    print(json.dumps(res, indent=2) if args.json else f"Added task {tid} -> {args.owner}: {args.title}")
    return 0


def cmd_complete_task(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    for task in state.get("tasks", []):
        if task.get("id") == args.id:
            task["status"] = "done"
            task["outcome"] = args.outcome
            task["lesson"] = args.lesson or ""
            learning = None
            if args.lesson:
                learnings = state.setdefault("learnings", [])
                learning = {
                    "id": f"L-{len(learnings) + 1:02d}",
                    "employee": task["owner"],
                    "task_id": task["id"],
                    "lesson": args.lesson,
                    "promoted": False,
                }
                learnings.insert(0, learning)
            state.setdefault("audit_log", []).insert(
                0, {"ts": _now_ts(), "message": f"Completed {task['id']} ({task['owner']}); captured lesson={bool(learning)}."}
            )
            save_state(path, state)
            res = {"status": "PASS", "task": task, "learning": learning}
            print(json.dumps(res, indent=2) if args.json else f"Completed {task['id']} ({task['owner']})")
            return 0
    raise ValueError(f"Task ID not found: {args.id}")


def cmd_export_skill(args: argparse.Namespace) -> int:
    if not SLUG_RE.match(args.slug) or len(args.slug) > 64:
        raise ValueError(f"Skill slug '{args.slug}' must be lowercase kebab-case <= 64 chars.")
    path = Path(args.state_file)
    state = load_state(path)
    emp = next((e for e in state.get("employees", []) if e["id"] == args.employee), None)
    if not emp:
        raise ValueError(f"Employee not found: {args.employee}")

    lessons = [l for l in state.get("learnings", []) if l.get("employee") == args.employee]
    lesson_lines = (
        [f"- ({l['task_id']}) {l['lesson']}" for l in lessons]
        if lessons
        else ["- Verify inputs and acceptance criteria before delivering output."]
    )
    duties_lines = [f"- {d}" for d in emp.get("duties", [])] or ["- Execute assigned position workflow cleanly."]
    comp_name = state["company"].get("name", "Company")
    kpi = state["company"].get("north_star_kpi") or "company operational goals"

    description = (
        f"Executes repeatable {emp['title']} ({emp['department']}) workflows for {comp_name} "
        f"aligned to {kpi}, applying position-specific lessons learned from prior tasks. "
        f"Don't use for unrelated departments or tasks outside {emp['title']} scope."
    )[:1000]

    skill_md = (
        f"---\n"
        f"name: {args.slug}\n"
        f"description: {description}\n"
        f"---\n\n"
        f"# {emp['title']} Position Skill (`{args.slug}`)\n\n"
        f"Graduated from verified task learnings for **{emp['id']} ({emp['title']})** at **{comp_name}**.\n\n"
        f"## Core Position Duties\n\n"
        + "\n".join(duties_lines)
        + "\n\n## Learned Operating Rules & Edge Cases\n\n"
        + "\n".join(lesson_lines)
        + "\n\n## Approval & Verification Gate\n\n"
        + f"- **Human Gate**: {emp.get('approval_gate', 'Human review before external or production actions')}\n"
        + "- Verify outputs against acceptance criteria and log new lessons back into `workforce.json`.\n"
    )

    skill_dir = Path(args.out_dir) / args.slug
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(skill_md, encoding="utf-8")

    for l in lessons:
        l["promoted"] = True
    state.setdefault("position_skills", []).append(
        {
            "slug": args.slug,
            "employee": emp["id"],
            "path": str(skill_file),
            "summary": f"{len(lessons)} lesson(s) graduated for {emp['title']}",
        }
    )
    state.setdefault("audit_log", []).insert(
        0, {"ts": _now_ts(), "message": f"Exported position skill '{args.slug}' for {emp['id']} -> {skill_file}"}
    )
    save_state(path, state)
    res = {"status": "PASS", "slug": args.slug, "skill_md": str(skill_file), "lessons_included": len(lessons)}
    print(json.dumps(res, indent=2) if args.json else f"Exported Position Skill: {skill_file} ({len(lessons)} lessons)")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state_file))
    state["assessment"] = compute_assessment(state)
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    title = str(state["company"].get("name") or "Digital Workforce")
    data_json = json.dumps(state).replace("</", "<\\/")
    html_out = tpl.replace("__TITLE__", html.escape(title)).replace("__DATA_JSON__", data_json)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_out, encoding="utf-8")
    res = {
        "status": "PASS",
        "output": str(out),
        "bytes": out.stat().st_size,
        "employees": len(state.get("employees", [])),
        "tasks": len(state.get("tasks", [])),
        "learnings": len(state.get("learnings", [])),
    }
    print(json.dumps(res, indent=2) if args.json else f"Rendered Command Center: {out} ({res['bytes']} bytes)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Operate a Digital Employee Workforce: intake assessment, headcount sizing, task learning, position-skill export, and HTML Command Center."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize a company workforce JSON state.")
    p_init.add_argument("state_file", help="Destination JSON file.")
    p_init.add_argument("--company", required=True, help="Company or business name.")
    p_init.add_argument("--industry", default="Technology / Services", help="Industry & business model.")
    p_init.add_argument("--stage", choices=("solo", "early", "scaling"), default="early", help="Company stage for initial roster sizing.")
    p_init.add_argument("--offer", default="", help="Core product/service offer.")
    p_init.add_argument("--icp", default="", help="Ideal Customer Profile.")
    p_init.add_argument("--kpi", default="", help="90-day North Star KPI.")
    p_init.add_argument("--daily-ops", default="", help="Recurring daily/weekly operations.")
    p_init.add_argument("--bottlenecks", default="", help="Top bottlenecks/time sinks.")
    p_init.add_argument("--guardrails", default="", help="Human-approval guardrails.")
    p_init.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_init.set_defaults(func=cmd_init)

    p_ass = sub.add_parser("assess", help="Check missing company info and recommend right-sized employee headcount.")
    p_ass.add_argument("state_file", help="Path to workforce JSON.")
    p_ass.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_ass.set_defaults(func=cmd_assess)

    p_hire = sub.add_parser("hire", help="Add a digital employee position.")
    p_hire.add_argument("state_file", help="Path to workforce JSON.")
    p_hire.add_argument("--title", required=True, help="Position title.")
    p_hire.add_argument("--department", default="operations", help="Department name.")
    p_hire.add_argument("--duties", required=True, help="Comma-separated recurring duties.")
    p_hire.add_argument("--worktree", default="", help="Optional isolated git worktree path.")
    p_hire.add_argument("--approval-gate", default="Human review before external/prod actions", help="Human approval gate.")
    p_hire.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_hire.set_defaults(func=cmd_hire)

    p_task = sub.add_parser("add-task", help="Assign a task to a digital employee.")
    p_task.add_argument("state_file", help="Path to workforce JSON.")
    p_task.add_argument("--owner", required=True, help="Employee ID (e.g., EMP-01).")
    p_task.add_argument("--pillar", default="Operations", help="Business pillar.")
    p_task.add_argument("--priority", choices=("P0", "P1", "P2"), default="P1", help="Priority.")
    p_task.add_argument("--title", required=True, help="Task title.")
    p_task.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_task.set_defaults(func=cmd_add_task)

    p_done = sub.add_parser("complete-task", help="Mark a task done and record a reusable position learning.")
    p_done.add_argument("state_file", help="Path to workforce JSON.")
    p_done.add_argument("--id", required=True, help="Task ID (e.g., T-01).")
    p_done.add_argument("--outcome", required=True, help="Verified deliverable/outcome.")
    p_done.add_argument("--lesson", default="", help="Reusable lesson learned for this position.")
    p_done.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_done.set_defaults(func=cmd_complete_task)

    p_exp = sub.add_parser("export-skill", help="Graduate a position's task learnings into an agentskills.io SKILL.md.")
    p_exp.add_argument("state_file", help="Path to workforce JSON.")
    p_exp.add_argument("--employee", required=True, help="Employee ID (e.g., EMP-01).")
    p_exp.add_argument("--slug", required=True, help="Kebab-case skill name (e.g., chief-of-staff-daily-pulse).")
    p_exp.add_argument("--out-dir", required=True, help="Parent directory where <slug>/SKILL.md will be written.")
    p_exp.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_exp.set_defaults(func=cmd_export_skill)

    p_ren = sub.add_parser("render", help="Render zero-CDN interactive HTML Digital Workforce Command Center.")
    p_ren.add_argument("state_file", help="Path to workforce JSON.")
    p_ren.add_argument("--output", "-o", required=True, help="Destination HTML path.")
    p_ren.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_ren.set_defaults(func=cmd_render)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
