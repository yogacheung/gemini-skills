#!/usr/bin/env python3
"""Manage phased project plans, lean skill-switching workers, test-gated tasks, and tickets."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        raise FileNotFoundError(f"State file not found: {state_path}")
    return json.loads(state_path.read_text(encoding="utf-8"))


def _save(state_path: Path, data: dict[str, Any]) -> None:
    data.setdefault("project", {})["updated_at"] = _now()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _recompute_phase_statuses(data: dict[str, Any]) -> None:
    tasks = data.get("tasks", [])
    tickets = data.get("tickets", [])
    for phase in data.get("phases", []):
        pid = phase["id"]
        ptasks = [t for t in tasks if t["phase_id"] == pid]
        open_tickets = [
            k for k in tickets if k["assigned_phase"] == pid and k["status"] != "CLOSED"
        ]
        if open_tickets or any(t["status"] == "FAILED" for t in ptasks):
            phase["status"] = "BLOCKED"
        elif ptasks and all(t["status"] == "PASSED" for t in ptasks):
            phase["status"] = "PASSED"
        elif any(t["status"] in {"IN_PROGRESS", "PASSED"} for t in ptasks):
            phase["status"] = "IN_PROGRESS"
        else:
            phase["status"] = "PENDING"


def _ready_tasks(data: dict[str, Any]) -> list[dict[str, Any]]:
    passed_ids = {t["id"] for t in data.get("tasks", []) if t.get("status") == "PASSED"}
    ready: list[dict[str, Any]] = []
    for task in data.get("tasks", []):
        if task.get("status") != "TODO":
            continue
        deps = task.get("depends_on", [])
        if all(dep in passed_ids for dep in deps):
            ready.append(task)
    return ready


def cmd_init(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    if state_path.exists() and not args.force:
        print(f"ERROR: {state_path} already exists (pass --force to overwrite).", file=sys.stderr)
        return 1
    now = _now()
    data = {
        "project": {
            "name": args.name,
            "summary": args.summary,
            "requirements_doc": args.requirements_doc,
            "max_workers": max(1, args.max_workers),
            "status": "DISCOVERY",
            "created_at": now,
            "updated_at": now,
        },
        "phases": [],
        "tasks": [],
        "tickets": [],
    }
    _save(state_path, data)
    _emit(args.json, {"status": "OK", "action": "init", "state": str(state_path)})
    return 0


def cmd_add_phase(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    if any(p["id"] == args.id for p in data["phases"]):
        print(f"ERROR: Phase '{args.id}' already exists.", file=sys.stderr)
        return 1
    data["phases"].append(
        {
            "id": args.id,
            "name": args.name,
            "goal": args.goal,
            "resources": [r.strip() for r in args.resources.split(",") if r.strip()],
            "status": "PENDING",
        }
    )
    if data["project"]["status"] == "DISCOVERY":
        data["project"]["status"] = "IN_PROGRESS"
    _save(state_path, data)
    _emit(args.json, {"status": "OK", "action": "add-phase", "phase_id": args.id})
    return 0


def cmd_add_task(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    if not any(p["id"] == args.phase for p in data["phases"]):
        print(f"ERROR: Phase '{args.phase}' not found.", file=sys.stderr)
        return 1
    if any(t["id"] == args.id for t in data["tasks"]):
        print(f"ERROR: Task '{args.id}' already exists.", file=sys.stderr)
        return 1
    deps = [d.strip() for d in args.depends_on.split(",") if d.strip()]
    data["tasks"].append(
        {
            "id": args.id,
            "phase_id": args.phase,
            "title": args.title,
            "role": args.role,
            "skill": args.skill,
            "worker": args.worker,
            "depends_on": deps,
            "resources": [r.strip() for r in args.resources.split(",") if r.strip()],
            "test_cmd": args.test_cmd,
            "test_evidence": "",
            "doc_path": args.doc_path,
            "notes": "",
            "status": "TODO",
            "updated_at": _now(),
        }
    )
    _recompute_phase_statuses(data)
    _save(state_path, data)
    _emit(args.json, {"status": "OK", "action": "add-task", "task_id": args.id})
    return 0


def cmd_dispatch(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    max_workers = max(1, int(data.get("project", {}).get("max_workers", 2)))
    in_progress = [t for t in data.get("tasks", []) if t.get("status") == "IN_PROGRESS"]
    ready = _ready_tasks(data)
    recommended_workers = min(max_workers, max(1, len(ready) + len(in_progress)))

    if not args.worker:
        payload = {
            "status": "OK",
            "max_workers": max_workers,
            "recommended_workers": recommended_workers if (ready or in_progress) else 0,
            "active_tasks": [
                {"id": t["id"], "worker": t.get("worker", ""), "skill": t.get("skill", "")}
                for t in in_progress
            ],
            "ready_queue": [
                {
                    "id": t["id"],
                    "phase_id": t["phase_id"],
                    "role": t["role"],
                    "skill": t.get("skill", ""),
                }
                for t in ready
            ],
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"Dispatch Queue — Ready: {len(ready)}, Active: {len(in_progress)}, "
                f"Recommended Workers: {payload['recommended_workers']}/{max_workers}"
            )
            for item in payload["ready_queue"]:
                print(
                    f"  READY {item['id']} ({item['phase_id']}) -> switch to role='{item['role']}', skill='{item['skill']}'"
                )
        return 0

    if not ready:
        _emit(args.json, {"status": "IDLE", "worker": args.worker, "reason": "No unblocked TODO tasks."})
        return 0

    if len(in_progress) >= max_workers:
        print(
            f"ERROR: WIP cap reached ({len(in_progress)}/{max_workers} active). Finish an active task before dispatching.",
            file=sys.stderr,
        )
        return 1

    # Prioritize tasks in phases with open tickets, otherwise earliest ready task
    blocked_phases = {
        k["assigned_phase"] for k in data.get("tickets", []) if k.get("status") != "CLOSED"
    }
    ready.sort(key=lambda t: (0 if t["phase_id"] in blocked_phases else 1))
    chosen = ready[0]
    chosen["status"] = "IN_PROGRESS"
    chosen["worker"] = args.worker
    chosen["updated_at"] = _now()
    _recompute_phase_statuses(data)
    _save(state_path, data)
    _emit(
        args.json,
        {
            "status": "ASSIGNED",
            "worker": args.worker,
            "task_id": chosen["id"],
            "role_hat": chosen["role"],
            "load_skill": chosen.get("skill", ""),
            "title": chosen["title"],
        },
    )
    return 0


def _update_task(args: argparse.Namespace, new_status: str) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    for task in data["tasks"]:
        if task["id"] == args.id:
            task["status"] = new_status
            if getattr(args, "evidence", ""):
                task["test_evidence"] = args.evidence
            if getattr(args, "notes", ""):
                task["notes"] = args.notes
            if getattr(args, "doc_path", ""):
                task["doc_path"] = args.doc_path
            task["updated_at"] = _now()
            _recompute_phase_statuses(data)
            _save(state_path, data)
            _emit(args.json, {"status": "OK", "task_id": args.id, "task_status": new_status})
            return 0
    print(f"ERROR: Task '{args.id}' not found.", file=sys.stderr)
    return 1


def cmd_create_ticket(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    if not any(p["id"] == args.phase for p in data["phases"]):
        print(f"ERROR: Assigned phase '{args.phase}' not found.", file=sys.stderr)
        return 1
    ticket_id = args.id or f"TKT-{len(data['tickets']) + 1:03d}"
    if any(k["id"] == ticket_id for k in data["tickets"]):
        print(f"ERROR: Ticket '{ticket_id}' already exists.", file=sys.stderr)
        return 1
    data["tickets"].append(
        {
            "id": ticket_id,
            "title": args.title,
            "task_id": args.task_id,
            "assigned_phase": args.phase,
            "severity": args.severity,
            "repro": args.repro,
            "resolution": "",
            "status": "OPEN",
            "created_at": _now(),
            "closed_at": "",
        }
    )
    _recompute_phase_statuses(data)
    _save(state_path, data)
    _emit(args.json, {"status": "OK", "action": "create-ticket", "ticket_id": ticket_id})
    return 0


def cmd_close_ticket(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    for ticket in data["tickets"]:
        if ticket["id"] == args.id:
            ticket["status"] = "CLOSED"
            ticket["resolution"] = args.resolution
            ticket["closed_at"] = _now()
            _recompute_phase_statuses(data)
            _save(state_path, data)
            _emit(args.json, {"status": "OK", "action": "close-ticket", "ticket_id": args.id})
            return 0
    print(f"ERROR: Ticket '{args.id}' not found.", file=sys.stderr)
    return 1


def cmd_set_project_status(args: argparse.Namespace) -> int:
    state_path = Path(args.state)
    data = _load(state_path)
    if args.status in {"READY", "DELIVERED"}:
        open_tickets = [k["id"] for k in data["tickets"] if k["status"] != "CLOSED"]
        unpassed = [t["id"] for t in data["tasks"] if t["status"] != "PASSED"]
        if open_tickets or unpassed:
            print(
                f"ERROR: Cannot mark {args.status}; open_tickets={open_tickets}, unpassed_tasks={unpassed}.",
                file=sys.stderr,
            )
            return 1
    data["project"]["status"] = args.status
    _save(state_path, data)
    _emit(args.json, {"status": "OK", "project_status": args.status})
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    data = _load(Path(args.state))
    tasks = data["tasks"]
    tickets = data["tickets"]
    passed = sum(1 for t in tasks if t["status"] == "PASSED")
    open_tickets = sum(1 for k in tickets if k["status"] != "CLOSED")
    active_workers = len({t.get("worker") for t in tasks if t.get("status") == "IN_PROGRESS" and t.get("worker")})
    max_workers = int(data.get("project", {}).get("max_workers", 2))
    summary = {
        "project": data["project"]["name"],
        "status": data["project"]["status"],
        "phases": len(data["phases"]),
        "tasks_passed": passed,
        "tasks_total": len(tasks),
        "open_tickets": open_tickets,
        "total_tickets": len(tickets),
        "active_workers": active_workers,
        "max_workers": max_workers,
        "ready_tasks": len(_ready_tasks(data)),
    }
    if args.json:
        print(json.dumps({"summary": summary, **data}, indent=2))
    else:
        print(
            f"{summary['project']} [{summary['status']}] — "
            f"Phases: {summary['phases']}, Tasks: {passed}/{len(tasks)} passed, "
            f"Workers: {active_workers}/{max_workers}, Ready: {summary['ready_tasks']}, "
            f"Open Tickets: {open_tickets}/{len(tickets)}"
        )
    return 0


def _emit(as_json: bool, payload: dict[str, Any]) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(" ".join(f"{k}={v}" for k, v in payload.items()))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Track phases, lean skill-switching workers, test-gated tasks, and tickets."
    )
    parser.add_argument(
        "--state",
        default="project-state.json",
        help="Path to project-state.json (default: project-state.json).",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize a new project-state.json.")
    p_init.add_argument("name", help="Project name.")
    p_init.add_argument("--summary", default="", help="Project goal summary.")
    p_init.add_argument("--requirements-doc", default="docs/REQUIREMENTS.md", help="Requirements path.")
    p_init.add_argument("--max-workers", type=int, default=2, help="Lean worker pool cap (default: 2).")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing state file.")

    p_phase = sub.add_parser("add-phase", help="Add a development phase.")
    p_phase.add_argument("id", help="Phase ID (e.g., P1).")
    p_phase.add_argument("name", help="Phase name.")
    p_phase.add_argument("--goal", default="", help="Phase objective.")
    p_phase.add_argument("--resources", default="", help="Comma-separated required resources/tools.")

    p_task = sub.add_parser("add-task", help="Assign a task to a phase.")
    p_task.add_argument("id", help="Task ID (e.g., T1.1).")
    p_task.add_argument("--phase", required=True, help="Target phase ID.")
    p_task.add_argument("--title", required=True, help="Task title.")
    p_task.add_argument("--role", default="Senior SWE", help="Role hat (PM, UX, Senior SWE, QA).")
    p_task.add_argument("--skill", default="gemini-strict-exec", help="Skill to load for this task.")
    p_task.add_argument("--worker", default="", help="Optional assigned worker ID (e.g., worker-1).")
    p_task.add_argument("--depends-on", default="", help="Comma-separated prerequisite task IDs.")
    p_task.add_argument("--resources", default="", help="Comma-separated resources/files.")
    p_task.add_argument("--test-cmd", default="", help="Acceptance test command.")
    p_task.add_argument("--doc-path", default="", help="Per-task documentation path.")

    p_disp = sub.add_parser("dispatch", help="Show ready queue or assign next unblocked task to a worker.")
    p_disp.add_argument("--worker", default="", help="Worker ID claiming the next unblocked task.")
    p_disp.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Emit JSON output.")

    p_pass = sub.add_parser("pass-task", help="Mark a task PASSED with test evidence.")
    p_pass.add_argument("id", help="Task ID.")
    p_pass.add_argument("--evidence", required=True, help="Verified test output summary.")
    p_pass.add_argument("--notes", default="", help="Implementation/doc notes.")
    p_pass.add_argument("--doc-path", default="", help="Updated doc path.")

    p_fail = sub.add_parser("fail-task", help="Mark a task FAILED with failure details.")
    p_fail.add_argument("id", help="Task ID.")
    p_fail.add_argument("--evidence", required=True, help="Failure output summary.")
    p_fail.add_argument("--notes", default="", help="Notes.")

    p_tkt = sub.add_parser("create-ticket", help="Create an issue ticket assigned to a phase.")
    p_tkt.add_argument("--id", default="", help="Optional ticket ID (auto-generated if omitted).")
    p_tkt.add_argument("--title", required=True, help="Issue summary.")
    p_tkt.add_argument("--phase", required=True, help="Assigned phase ID to fix the issue.")
    p_tkt.add_argument("--task-id", default="", help="Related task ID.")
    p_tkt.add_argument(
        "--severity",
        default="HIGH",
        choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"],
        help="Ticket severity.",
    )
    p_tkt.add_argument("--repro", default="", help="Reproduction steps or failing check.")

    p_cls = sub.add_parser("close-ticket", help="Close an issue ticket after verified fix.")
    p_cls.add_argument("id", help="Ticket ID.")
    p_cls.add_argument("--resolution", required=True, help="Fix and verification summary.")

    p_pstat = sub.add_parser("set-project-status", help="Update overall project status.")
    p_pstat.add_argument(
        "status",
        choices=["DISCOVERY", "IN_PROGRESS", "INTEGRATION", "READY", "DELIVERED"],
        help="Target project lifecycle status.",
    )

    sub.add_parser("status", help="Show project progress summary.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init":
            return cmd_init(args)
        if args.command == "add-phase":
            return cmd_add_phase(args)
        if args.command == "add-task":
            return cmd_add_task(args)
        if args.command == "dispatch":
            return cmd_dispatch(args)
        if args.command == "pass-task":
            return _update_task(args, "PASSED")
        if args.command == "fail-task":
            return _update_task(args, "FAILED")
        if args.command == "create-ticket":
            return cmd_create_ticket(args)
        if args.command == "close-ticket":
            return cmd_close_ticket(args)
        if args.command == "set-project-status":
            return cmd_set_project_status(args)
        if args.command == "status":
            return cmd_status(args)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
