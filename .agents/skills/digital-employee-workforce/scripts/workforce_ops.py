#!/usr/bin/env python3
"""Manage a Digital Employee Workforce: intake assessment, headcount sizing, task learning, position-skill export, and HTML Command Center rendering."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timedelta, timezone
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
        "integrations": {
            "gmail": {"enabled": False, "mode": "read_and_draft_only", "approval_required_to_send": True},
            "gdrive": {
                "enabled": False,
                "sync_dir": "",
                "folder_url": "",
                "auto_sync_on_task_change": True,
                "last_synced_at": "",
                "last_sync_event": "",
            },
            "calendar": {"enabled": False, "mode": "read_and_propose", "standup_time": "09:00"},
        },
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


def _ensure_integrations(state: dict[str, Any]) -> dict[str, Any]:
    integ = state.setdefault("integrations", {})
    integ.setdefault("gmail", {"enabled": False, "mode": "read_and_draft_only", "approval_required_to_send": True})
    integ.setdefault(
        "gdrive",
        {
            "enabled": False,
            "sync_dir": "",
            "folder_url": "",
            "auto_sync_on_task_change": True,
            "last_synced_at": "",
            "last_sync_event": "",
        },
    )
    integ.setdefault("calendar", {"enabled": False, "mode": "read_and_propose", "standup_time": "09:00"})
    return integ


def _build_status_markdown(state: dict[str, Any], trigger_event: str) -> str:
    comp = state.get("company") or {}
    tasks = state.get("tasks", [])
    statuses = ("open", "backlog", "in_progress", "review", "postponed", "done")
    by_st = {s: sum(1 for t in tasks if t.get("status") == s) for s in statuses}
    lines = [
        f"# {comp.get('name', 'Digital Workforce')} — Live Monitor",
        f"- **Updated**: {_now_ts()} ({trigger_event})",
        f"- **North Star KPI**: {comp.get('north_star_kpi') or 'TBD'}",
        f"- **Tasks**: open={by_st['open']}, backlog={by_st['backlog']}, in_progress={by_st['in_progress']}, review={by_st['review']}, postponed={by_st['postponed']}, done={by_st['done']}",
        f"- **Employees**: {len(state.get('employees', []))} | **Learnings**: {len(state.get('learnings', []))} | **Position Skills**: {len(state.get('position_skills', []))} | **Comms**: {len(state.get('communications', []))}",
        "",
        "## Task Status",
    ]
    for t in tasks:
        mark = "x" if t.get("status") == "done" else " "
        note = f" (Postponed: {t.get('postpone_reason')})" if t.get("status") == "postponed" and t.get("postpone_reason") else ""
        lines.append(f"- [{mark}] **{t['id']}** `{t.get('status')}` ({t.get('owner')} / {t.get('priority')}) {t.get('title')}{note}")
    return "\n".join(lines) + "\n"


def _sync_drive_monitor(state: dict[str, Any], trigger_event: str, override_dir: str = "") -> dict[str, Any] | None:
    integ = _ensure_integrations(state)
    gd = integ["gdrive"]
    sync_dir_str = override_dir or str(gd.get("sync_dir") or "").strip()
    if not sync_dir_str:
        return None

    sync_dir = Path(sync_dir_str).expanduser()
    sync_dir.mkdir(parents=True, exist_ok=True)
    ts = _now_ts()
    gd["last_synced_at"] = ts
    gd["last_sync_event"] = trigger_event

    # 1. Render interactive Command Center HTML
    state["assessment"] = compute_assessment(state)
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    title = str(state["company"].get("name") or "Digital Workforce")
    data_json = json.dumps(state).replace("</", "<\\/")
    html_out = tpl.replace("__TITLE__", html.escape(title)).replace("__DATA_JSON__", data_json)
    html_file = sync_dir / "command_center.html"
    html_file.write_text(html_out, encoding="utf-8")

    # 2. Write workforce.json, mobile-friendly workforce_status.md, and sync_manifest.json
    json_file = sync_dir / "workforce.json"
    json_file.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    md_file = sync_dir / "workforce_status.md"
    md_file.write_text(_build_status_markdown(state, trigger_event), encoding="utf-8")

    tasks = state.get("tasks", [])
    manifest = {
        "company": title,
        "synced_at": ts,
        "trigger_event": trigger_event,
        "folder_url": gd.get("folder_url", ""),
        "files": ["command_center.html", "workforce_status.md", "workforce.json"],
        "task_counts": {s: sum(1 for t in tasks if t.get("status") == s) for s in ("open", "backlog", "in_progress", "review", "postponed", "done")},
    }
    manifest_file = sync_dir / "sync_manifest.json"
    manifest_file.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"sync_dir": str(sync_dir), "synced_at": ts, "trigger_event": trigger_event, "files": manifest["files"]}


def _maybe_auto_sync_drive(state: dict[str, Any], trigger_event: str) -> dict[str, Any] | None:
    gd = _ensure_integrations(state)["gdrive"]
    if gd.get("enabled") and gd.get("auto_sync_on_task_change", True) and gd.get("sync_dir"):
        return _sync_drive_monitor(state, trigger_event)
    return None


def cmd_connect_workspace(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    integ = _ensure_integrations(state)

    if args.gmail is not None:
        integ["gmail"]["enabled"] = args.gmail
    if args.calendar is not None:
        integ["calendar"]["enabled"] = args.calendar
    if args.gdrive is not None:
        integ["gdrive"]["enabled"] = args.gdrive
    if args.gdrive_dir is not None:
        integ["gdrive"]["sync_dir"] = args.gdrive_dir
        if args.gdrive is None and args.gdrive_dir.strip():
            integ["gdrive"]["enabled"] = True
    if args.gdrive_folder_url is not None:
        integ["gdrive"]["folder_url"] = args.gdrive_folder_url
    if args.auto_sync is not None:
        integ["gdrive"]["auto_sync_on_task_change"] = args.auto_sync

    state.setdefault("audit_log", []).insert(
        0,
        {
            "ts": _now_ts(),
            "message": (
                f"Updated Google Workspace connectors: gmail={integ['gmail']['enabled']}, "
                f"gdrive={integ['gdrive']['enabled']}, calendar={integ['calendar']['enabled']}."
            ),
        },
    )
    sync_info = _maybe_auto_sync_drive(state, "connect-workspace")
    save_state(path, state)
    res = {"status": "PASS", "integrations": integ, "drive_sync": sync_info}
    print(json.dumps(res, indent=2) if args.json else f"Updated Google Workspace integrations (drive_synced={bool(sync_info)})")
    return 0


def cmd_sync_drive(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    sync_info = _sync_drive_monitor(state, "manual-sync", override_dir=args.gdrive_dir or "")
    if not sync_info:
        raise ValueError("No Google Drive sync directory configured. Pass --gdrive-dir or run connect-workspace first.")
    state.setdefault("audit_log", []).insert(
        0, {"ts": _now_ts(), "message": f"Synced live monitor to Google Drive dir: {sync_info['sync_dir']}"}
    )
    save_state(path, state)
    res = {"status": "PASS", "drive_sync": sync_info}
    print(json.dumps(res, indent=2) if args.json else f"Synced live monitor -> {sync_info['sync_dir']}")
    return 0


def _post_comm(state: dict[str, Any], sender: str, recipient: str, task_id: str, message: str) -> dict[str, Any]:
    comms = state.setdefault("communications", [])
    entry = {"ts": _now_ts(), "from": sender, "to": recipient, "task_id": task_id, "message": message}
    comms.insert(0, entry)
    if len(comms) > 100:
        del comms[100:]
    return entry


def _match_best_employee(state: dict[str, Any], title: str, pillar: str) -> tuple[dict[str, Any], bool]:
    """Match a task to the best specialist employee; return (employee, matched_specialist)."""
    emps = state.get("employees", [])
    tokens = set(re.findall(r"[a-z0-9]{3,}", f"{title} {pillar}".lower()))
    best_emp = None
    best_score = 0
    for emp in emps:
        if emp["id"] == "EMP-01":
            continue
        profile = f"{emp.get('title', '')} {emp.get('department', '')} {' '.join(emp.get('duties', []))}".lower()
        profile_tokens = set(re.findall(r"[a-z0-9]{3,}", profile))
        score = len(tokens & profile_tokens)
        if score > best_score:
            best_score = score
            best_emp = emp
    if best_emp and best_score >= 1:
        return best_emp, True
    # Fallback: Chief of Staff picks up and routes to least-loaded non-CoS employee (or EMP-01)
    candidates = [e for e in emps if e["id"] != "EMP-01"] or emps
    tasks = state.get("tasks", [])
    least_loaded = min(
        candidates,
        key=lambda e: sum(1 for t in tasks if t.get("owner") == e["id"] and t.get("status") not in ("done", "postponed")),
    )
    return least_loaded, False


def cmd_update_task(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    for task in state.get("tasks", []):
        if task.get("id") == args.id:
            old_status = task.get("status")
            if args.status:
                task["status"] = args.status
            if args.notes is not None:
                task["outcome"] = args.notes
            if getattr(args, "postpone_reason", None) is not None:
                task["postpone_reason"] = args.postpone_reason
            if getattr(args, "owner", None):
                task["owner"] = args.owner
            event = f"update-task:{task['id']}:{old_status}->{task['status']}"
            state.setdefault("audit_log", []).insert(
                0, {"ts": _now_ts(), "message": f"Updated {task['id']} ({task['owner']}): {old_status} -> {task['status']}"}
            )
            sync_info = _maybe_auto_sync_drive(state, event)
            save_state(path, state)
            res = {"status": "PASS", "task": task, "drive_sync": sync_info}
            print(
                json.dumps(res, indent=2)
                if args.json
                else f"Updated {task['id']} -> {task['status']} (drive_synced={bool(sync_info)})"
            )
            return 0
    raise ValueError(f"Task ID not found: {args.id}")


def cmd_add_task(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    state = load_state(path)
    emp_ids = {e["id"] for e in state.get("employees", [])}
    owner = (args.owner or "OPEN").strip().upper()
    if owner != "OPEN" and owner not in emp_ids:
        raise ValueError(f"Unknown employee owner '{owner}'. Use OPEN or one of: {', '.join(sorted(emp_ids))}")
    tasks = state.setdefault("tasks", [])
    tid = f"T-{len(tasks) + 1:02d}"
    status = "open" if owner == "OPEN" else "backlog"
    task = {
        "id": tid,
        "title": args.title,
        "owner": owner,
        "pillar": args.pillar,
        "priority": args.priority,
        "status": status,
        "outcome": "",
        "lesson": "",
        "postpone_reason": "",
    }
    tasks.append(task)
    state.setdefault("audit_log", []).insert(0, {"ts": _now_ts(), "message": f"Created {tid} ({owner} / {status}): {args.title}"})
    sync_info = _maybe_auto_sync_drive(state, f"add-task:{tid}")
    save_state(path, state)
    res = {"status": "PASS", "task": task, "drive_sync": sync_info}
    print(json.dumps(res, indent=2) if args.json else f"Added task {tid} -> {owner} ({status}): {args.title}")
    return 0


def _generate_idle_mission(state: dict[str, Any], emp: dict[str, Any]) -> dict[str, str]:
    """Generate a KPI-aligned mission with deadline, plan, and strategy for an idle employee."""
    dept = (emp.get("department") or "operations").lower()
    kpi = str((state.get("company") or {}).get("north_star_kpi") or "90-day North Star KPI")
    due_3d = (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d")
    due_5d = (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%d")
    templates: dict[str, dict[str, str]] = {
        "growth": {
            "pillar": "Growth & B2B",
            "title": "Launch 48h Trial-to-Term WhatsApp follow-up & Buddy 10% referral campaign",
            "deadline": due_3d,
            "strategy": f"Convert HK$350 trial parents into 12-week enrollments to accelerate: {kpi[:80]}",
            "plan": "1) Draft EN/ZH 48h rebate reminder; 2) Add Buddy 10% code (BUDDY10) prompt; 3) Prepare 5-school follow-up cadence.",
        },
        "qa": {
            "pillar": "QA & Compliance",
            "title": "Run pre-launch PDPO zero-tracker, /about & /camps mobile 375px regression audit",
            "deadline": due_3d,
            "strategy": "Guarantee zero conversion blockers or privacy leaks before driving live Instagram traffic.",
            "plan": "1) Audit /about, /camps, /enroll on 375px & 1440px; 2) Confirm zero ad scripts on Student Portal; 3) Log pass report.",
        },
        "content": {
            "pillar": "Social Media",
            "title": "Draft Week 2 bilingual Instagram Reels & HuskyLens AI Vision carousel batch",
            "deadline": due_5d,
            "strategy": "Build parent trust with real 2026 LEGO 45520 + HuskyLens demos instead of generic coding ads.",
            "plan": "1) Script 15s HuskyLens demo Reel; 2) Outline 12-week journey carousel; 3) Attach HK$350 Trial CTA.",
        },
        "engineering": {
            "pillar": "Engineering",
            "title": "Automate bilingual enrollment confirmation email & LEMP backup verification script",
            "deadline": due_5d,
            "strategy": "Eliminate manual enrollment follow-up and harden MySQL 8.0 production reliability.",
            "plan": "1) Wire Resend/SMTP confirmation template with QR check-in code; 2) Add nightly mysqldump check; 3) Run API test suite.",
        },
        "operations": {
            "pillar": "Operations & Strategy",
            "title": "Publish weekly Pilot Cohort 1 KPI scoreboard, seat-cap forecast & founder brief",
            "deadline": due_3d,
            "strategy": f"Keep all 6 digital employees aligned to: {kpi[:80]}",
            "plan": "1) Aggregate cohort fill rates & verified HKD revenue; 2) Flag bottlenecks; 3) Set next week's P0 priorities.",
        },
    }
    return templates.get(dept, templates["operations"])


def cmd_auto_cycle(args: argparse.Namespace) -> int:
    """Run an autonomous daily work cycle: hold strategy meeting if anyone is idle, create missions with deadlines/plans, auto-triage, pick up backlog, follow up, and auto-review."""
    path = Path(args.state_file)
    state = load_state(path)
    emps = state.get("employees", [])
    tasks = state.get("tasks", [])
    prio_rank = {"P0": 0, "P1": 1, "P2": 2}
    actions: list[str] = []

    # 0. Idle-Employee Strategy Meeting: if any employee has 0 active & 0 backlog tasks, convene a strategy meeting & create new missions
    idle_emps = [
        e for e in emps
        if not any(t.get("owner") == e["id"] and t.get("status") in ("in_progress", "backlog") for t in tasks)
    ]
    if idle_emps:
        meeting_id = f"MTG-{len(state.get('meetings', [])) + 1:02d}"
        new_missions: list[str] = []
        attendees = list({*(e["id"] for e in idle_emps), "EMP-01"})
        for emp in idle_emps:
            spec = _generate_idle_mission(state, emp)
            # Avoid duplicate identical active titles
            if any(t.get("title") == spec["title"] and t.get("status") != "done" for t in tasks):
                continue
            tid = f"T-{len(tasks) + 1:02d}"
            tasks.append({
                "id": tid,
                "title": spec["title"],
                "owner": "OPEN",
                "pillar": spec["pillar"],
                "priority": "P1",
                "status": "open",
                "deadline": spec["deadline"],
                "strategy": spec["strategy"],
                "plan": spec["plan"],
                "outcome": "",
                "lesson": "",
                "postpone_reason": "",
            })
            new_missions.append(f"{tid} (Due {spec['deadline']}): {spec['title']}")
            actions.append(f"{meeting_id} created {tid}")
        if new_missions:
            meeting = {
                "id": meeting_id,
                "ts": _now_ts(),
                "attendees": sorted(attendees),
                "agenda": "Idle-capacity strategy sync — align new missions, deadlines & execution plans to 90-day North Star KPI",
                "decisions": new_missions,
            }
            state.setdefault("meetings", []).insert(0, meeting)
            _post_comm(
                state,
                "EMP-01",
                "ALL",
                meeting_id,
                f"Held Strategy Meeting {meeting_id} with {', '.join(sorted(attendees))}. Created {len(new_missions)} new KPI missions with deadlines & plans: " + " | ".join(new_missions),
            )

    # 1. Auto-triage all OPEN / UNASSIGNED tasks
    for t in tasks:
        if t.get("status") == "open" or t.get("owner") in ("", "OPEN", "UNASSIGNED"):
            if t.get("status") in ("done", "postponed"):
                continue
            target_emp, matched = _match_best_employee(state, t.get("title", ""), t.get("pillar", ""))
            t["owner"] = target_emp["id"]
            t["status"] = "backlog"
            if matched:
                msg = f"Auto-claimed {t['id']} ('{t['title']}') based on {target_emp['department']} duties."
                _post_comm(state, target_emp["id"], "ALL", t["id"], msg)
                actions.append(f"{target_emp['id']} claimed {t['id']}")
            else:
                msg = f"No direct specialist match for {t['id']}; Chief of Staff triaged and assigned to {target_emp['id']} ({target_emp['title']})."
                _post_comm(state, "EMP-01", target_emp["id"], t["id"], msg)
                actions.append(f"EMP-01 assigned {t['id']} -> {target_emp['id']}")

    # 2. Idle employees pick up their top backlog task into in_progress
    for emp in emps:
        active = [t for t in tasks if t.get("owner") == emp["id"] and t.get("status") == "in_progress"]
        if not active:
            backlog = sorted(
                [t for t in tasks if t.get("owner") == emp["id"] and t.get("status") == "backlog"],
                key=lambda x: prio_rank.get(x.get("priority", "P1"), 1),
            )
            if backlog:
                top = backlog[0]
                top["status"] = "in_progress"
                due_note = f" (Deadline: {top['deadline']})" if top.get("deadline") else ""
                _post_comm(
                    state,
                    emp["id"],
                    "EMP-01",
                    top["id"],
                    f"Picked up {top['id']} ({top['priority']}){due_note} from backlog and started execution.",
                )
                actions.append(f"{emp['id']} started {top['id']}")

    # 3. Follow-ups & peer coordination on active and review tasks
    in_prog = [t for t in tasks if t.get("status") == "in_progress"]
    for t in in_prog:
        peer = "EMP-03" if t.get("owner") == "EMP-02" else ("EMP-04" if t.get("owner") == "EMP-06" else "EMP-01")
        _post_comm(
            state,
            t["owner"],
            peer,
            t["id"],
            f"Daily check-in on {t['id']}: actively executing; will hand off to {peer} / Human Gate once verification passes.",
        )

    review_tasks = [t for t in tasks if t.get("status") == "review"]
    high_risk_re = re.compile(r"\b(deploy|refund|delete|pdpo|brc|insurance|stripe|fps|payme)\b", re.I)
    cos_approved: list[str] = []
    escalated: list[str] = []
    for t in review_tasks:
        is_high_risk = bool(high_risk_re.search(f"{t.get('title', '')} {t.get('pillar', '')}"))
        if getattr(args, "cos_approve", True) and not is_high_risk:
            t["status"] = "done"
            t["outcome"] = (t.get("outcome") or "Deliverable ready") + " [Approved by EMP-01 Chief of Staff]"
            _post_comm(
                state,
                "EMP-01",
                t.get("owner", "ALL"),
                t["id"],
                f"Chief of Staff reviewed and approved {t['id']} ('{t['title']}'). Moved to done.",
            )
            cos_approved.append(t["id"])
            actions.append(f"EMP-01 approved {t['id']}")
        else:
            escalated.append(t["id"])

    if escalated:
        _post_comm(
            state,
            "EMP-01",
            "FOUNDER",
            escalated[0],
            f"Chief of Staff pre-reviewed {len(escalated)} high-risk item(s) requiring final Founder sign-off ({', '.join(escalated)}).",
        )
        actions.append(f"EMP-01 escalated {len(escalated)} high-risk review tasks to Founder")

    state.setdefault("audit_log", []).insert(
        0, {"ts": _now_ts(), "message": f"Autonomous cycle completed ({len(actions)} actions, {len(in_prog)} in_progress, {len(review_tasks)} in review)."}
    )
    sync_info = _maybe_auto_sync_drive(state, "auto-cycle")
    save_state(path, state)
    res = {"status": "PASS", "actions": actions, "drive_sync": sync_info}
    print(json.dumps(res, indent=2) if args.json else f"Autonomous cycle complete: {', '.join(actions) or 'steady state'}")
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
            sync_info = _maybe_auto_sync_drive(state, f"complete-task:{task['id']}")
            save_state(path, state)
            res = {"status": "PASS", "task": task, "learning": learning, "drive_sync": sync_info}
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

    p_task = sub.add_parser("add-task", help="Create an open or assigned task (defaults to OPEN for auto-pickup / Chief of Staff triage).")
    p_task.add_argument("state_file", help="Path to workforce JSON.")
    p_task.add_argument("--owner", default="OPEN", help="Employee ID (e.g., EMP-01) or OPEN for automatic pickup.")
    p_task.add_argument("--pillar", default="Operations", help="Business pillar.")
    p_task.add_argument("--priority", choices=("P0", "P1", "P2"), default="P1", help="Priority.")
    p_task.add_argument("--title", required=True, help="Task title.")
    p_task.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_task.set_defaults(func=cmd_add_task)

    p_upd = sub.add_parser("update-task", help="Update any task status/notes/postpone reason and auto-sync the Google Drive monitor.")
    p_upd.add_argument("state_file", help="Path to workforce JSON.")
    p_upd.add_argument("--id", required=True, help="Task ID (e.g., T-01).")
    p_upd.add_argument("--status", choices=("open", "backlog", "in_progress", "review", "postponed", "done"), required=True, help="New task status.")
    p_upd.add_argument("--notes", default=None, help="Optional status note or deliverable summary.")
    p_upd.add_argument("--postpone-reason", default=None, help="Reason or target date when postponing a task.")
    p_upd.add_argument("--owner", default=None, help="Optional new owner ID.")
    p_upd.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_upd.set_defaults(func=cmd_update_task)

    p_auto = sub.add_parser("auto-cycle", help="Run autonomous daily cycle: auto-triage open tasks, pick up backlog, follow up, and log inter-employee comms.")
    p_auto.add_argument("state_file", help="Path to workforce JSON.")
    p_auto.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_auto.set_defaults(func=cmd_auto_cycle)

    p_ws = sub.add_parser("connect-workspace", help="Configure optional Gmail, Google Drive Monitor, and Google Calendar integrations.")
    p_ws.add_argument("state_file", help="Path to workforce JSON.")
    p_ws.add_argument("--gmail", action=argparse.BooleanOptionalAction, default=None, help="Enable/disable Gmail triage & draft integration.")
    p_ws.add_argument("--gdrive", action=argparse.BooleanOptionalAction, default=None, help="Enable/disable Google Drive live monitor.")
    p_ws.add_argument("--calendar", action=argparse.BooleanOptionalAction, default=None, help="Enable/disable Google Calendar standup/deadline sync.")
    p_ws.add_argument("--gdrive-dir", default=None, help="Local synced Google Drive folder path for live monitor output.")
    p_ws.add_argument("--gdrive-folder-url", default=None, help="Optional Google Drive folder URL shown in the Command Center.")
    p_ws.add_argument("--auto-sync", action=argparse.BooleanOptionalAction, default=None, help="Auto-sync Drive monitor after any task status change (default: true).")
    p_ws.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_ws.set_defaults(func=cmd_connect_workspace)

    p_sync = sub.add_parser("sync-drive", help="Sync live Command Center HTML, status Markdown, and JSON to the Google Drive folder.")
    p_sync.add_argument("state_file", help="Path to workforce JSON.")
    p_sync.add_argument("--gdrive-dir", default="", help="Optional override for synced Google Drive folder path.")
    p_sync.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_sync.set_defaults(func=cmd_sync_drive)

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
