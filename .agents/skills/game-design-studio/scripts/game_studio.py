#!/usr/bin/env python3
"""Manage a Game Design Bible JSON state and render a zero-CDN interactive HTML tracker."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "resources" / "game_bible_template.html"
VALID_DISCIPLINES = ("design", "code", "art", "audio", "qa")
VALID_PRIORITIES = ("P0", "P1", "P2")
VALID_STATUSES = ("todo", "in_progress", "review", "done")


def default_bible(
    title: str,
    genre: str,
    platforms: list[str],
    engine: str,
    hook: str,
) -> dict[str, Any]:
    platform_notes = []
    for plat in platforms:
        low = plat.lower()
        if "mobile" in low or "ios" in low or "android" in low:
            platform_notes.append({"platform": plat, "controls": "Touch safe zones + haptic feedback", "target": "60 FPS, < 200 MB install"})
        elif "web" in low:
            platform_notes.append({"platform": plat, "controls": "Mouse + keyboard + touch parity", "target": "Initial load < 15 MB, WebGL2"})
        elif "console" in low or "switch" in low:
            platform_notes.append({"platform": plat, "controls": "Gamepad-first navigation, 10-ft UI", "target": "Locked frame pacing, TRC compliance"})
        else:
            platform_notes.append({"platform": plat, "controls": "Keyboard/mouse + gamepad hot-swap", "target": "60+ FPS, ultrawide HUD scaling"})

    return {
        "meta": {
            "title": title,
            "genre": genre,
            "engine": engine,
            "platforms": platforms,
            "current_phase": "Concept",
            "audience": "Core indie & genre fans",
            "hook": hook or f"A {genre} adventure built in {engine} for {', '.join(platforms)}.",
            "pillars": [
                "Responsive, readable 30-second core gameplay loop",
                "Cohesive world-building expressed through environment and UI",
                "Scope-disciplined vertical slice before content expansion",
            ],
        },
        "story": {
            "premise": "Describe the central conflict, stakes, and player goal in 2-3 sentences.",
            "world_background": "Summarize the setting history, rules of the world, and visual tone.",
            "acts": [
                {"act": "Act 1 — Inciting Hook", "summary": "Introduce core verb, world stakes, and first major obstacle within 5 minutes."},
                {"act": "Act 2 — Escalation & Twist", "summary": "Deepen mechanics, reveal faction tension, and test player mastery."},
                {"act": "Act 3 — Climax & Resolution", "summary": "Combine all learned mechanics in a memorable finale with clear payoff."},
            ],
            "regions": [
                {"name": "Hub Sanctuary", "biome": "Safe Outpost", "description": "Rest, upgrades, NPC dialogue, and mission select."},
                {"name": "Frontier Zone", "biome": "Ruined Expanse", "description": "Onboarding biome teaching movement, hazards, and core loop."},
            ],
        },
        "characters": [
            {
                "name": "Protagonist",
                "role": "Playable Hero",
                "faction": "Vanguard",
                "abilities": ["Primary Action", "Mobility Skill", "Signature Ability"],
                "arc": "Grows from reluctant survivor to decisive leader.",
            }
        ],
        "gameplay": {
            "core_loop": [
                "Observe encounter / objective",
                "Execute primary mechanic & movement",
                "Earn resource / narrative feedback",
                "Upgrade kit and enter next challenge",
            ],
            "mechanics": [
                {"name": "Core Verb", "description": "Primary player interaction tuned for crisp anticipation and impact."},
                {"name": "Progression", "description": "Meaningful build choices without runaway power creep."},
            ],
            "platform_notes": platform_notes,
        },
        "ui_ux": {
            "art_direction": "High-contrast silhouettes, readable figure-ground separation, and restrained HUD clutter.",
            "palette": [
                {"name": "Deep Surface", "hex": "#0a0e1a"},
                {"name": "Primary Accent", "hex": "#38bdf8"},
                {"name": "Highlight / Reward", "hex": "#f59e0b"},
                {"name": "Danger / Alert", "hex": "#f43f5e"},
            ],
            "screens": [
                {"name": "Title & Save Select", "purpose": "Fast entry into gameplay within 2 clicks"},
                {"name": "Active HUD", "purpose": "Health/resource, objective cue, and cooldown bar (<= 4 clusters)"},
                {"name": "Pause & Settings", "purpose": "Audio sliders, input remapping, accessibility toggles"},
            ],
            "accessibility": [
                {"item": "Subtitles with speaker labels and readable contrast", "done": False},
                {"item": "Colorblind-safe icons/shapes (not color alone)", "done": False},
                {"item": "Remappable keyboard/gamepad controls", "done": False},
                {"item": "Screen-shake and flash reduction toggle", "done": False},
            ],
            "audio_cues": [
                "Distinct impact & confirmation SFX layered over ambient loop",
                "Dynamic music intensity shift between exploration and high-stakes states",
            ],
        },
        "tasks": [
            {"id": "T-01", "phase": "Concept", "discipline": "design", "priority": "P0", "title": "Lock 1-page pitch, 3 pillars, and core loop", "status": "in_progress", "notes": ""},
            {"id": "T-02", "phase": "Prototype", "discipline": "code", "priority": "P0", "title": "Build greybox playable core-loop prototype", "status": "todo", "notes": ""},
            {"id": "T-03", "phase": "Vertical Slice", "discipline": "art", "priority": "P1", "title": "Establish hero silhouette, biome palette, and HUD kit", "status": "todo", "notes": ""},
            {"id": "T-04", "phase": "Vertical Slice", "discipline": "audio", "priority": "P1", "title": "Add core action SFX and exploration ambience", "status": "todo", "notes": ""},
            {"id": "T-05", "phase": "Alpha", "discipline": "qa", "priority": "P1", "title": "Run blind playtest and verify onboarding + accessibility", "status": "todo", "notes": ""},
        ],
        "risks": [
            {"id": "R-01", "risk": "Feature/content scope creep before vertical slice is fun", "mitigation": "Freeze content count until greybox playtest passes"},
        ],
    }


def load_bible(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Game bible JSON not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "meta" not in data:
        raise ValueError("Invalid game bible JSON structure.")
    return data


def save_bible(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    data = default_bible(args.title, args.genre, args.platforms, args.engine, args.hook or "")
    save_bible(path, data)
    res = {"status": "PASS", "path": str(path), "title": args.title, "tasks": len(data["tasks"])}
    print(json.dumps(res, indent=2) if args.json else f"Initialized Game Design Bible: {path} ({args.title})")
    return 0


def cmd_add_character(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    data = load_bible(path)
    abilities = [a.strip() for a in args.abilities.split(",") if a.strip()] if args.abilities else []
    entry = {
        "name": args.name,
        "role": args.role,
        "faction": args.faction,
        "abilities": abilities,
        "arc": args.arc,
    }
    data.setdefault("characters", []).append(entry)
    save_bible(path, data)
    res = {"status": "PASS", "character": entry, "total_characters": len(data["characters"])}
    print(json.dumps(res, indent=2) if args.json else f"Added character '{args.name}' ({args.role}) -> {path}")
    return 0


def cmd_add_task(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    data = load_bible(path)
    tasks = data.setdefault("tasks", [])
    next_id = f"T-{len(tasks) + 1:02d}"
    task = {
        "id": next_id,
        "phase": args.phase,
        "discipline": args.discipline,
        "priority": args.priority,
        "title": args.title,
        "status": "todo",
        "notes": args.notes or "",
    }
    tasks.append(task)
    save_bible(path, data)
    res = {"status": "PASS", "task": task, "total_tasks": len(tasks)}
    print(json.dumps(res, indent=2) if args.json else f"Added task {next_id}: {args.title}")
    return 0


def cmd_update_task(args: argparse.Namespace) -> int:
    path = Path(args.state_file)
    data = load_bible(path)
    for task in data.get("tasks", []):
        if task.get("id") == args.id:
            if args.status:
                task["status"] = args.status
            if args.notes is not None:
                task["notes"] = args.notes
            save_bible(path, data)
            res = {"status": "PASS", "task": task}
            print(json.dumps(res, indent=2) if args.json else f"Updated {args.id} -> status={task['status']}")
            return 0
    msg = f"Task ID not found: {args.id}"
    print(json.dumps({"status": "FAIL", "error": msg}, indent=2) if args.json else f"ERROR: {msg}", file=sys.stderr)
    return 1


def cmd_summary(args: argparse.Namespace) -> int:
    data = load_bible(Path(args.state_file))
    tasks = data.get("tasks", [])
    by_status = {s: sum(1 for t in tasks if t.get("status") == s) for s in VALID_STATUSES}
    by_disc = {d: sum(1 for t in tasks if t.get("discipline") == d) for d in VALID_DISCIPLINES}
    pct = round((by_status["done"] / max(1, len(tasks))) * 100, 1)
    summary = {
        "status": "PASS",
        "title": data["meta"].get("title"),
        "genre": data["meta"].get("genre"),
        "engine": data["meta"].get("engine"),
        "platforms": data["meta"].get("platforms", []),
        "characters": len(data.get("characters", [])),
        "total_tasks": len(tasks),
        "completion_pct": pct,
        "by_status": by_status,
        "by_discipline": by_disc,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"{summary['title']} ({summary['genre']} | {summary['engine']} | {', '.join(summary['platforms'])})")
        print(f"Progress: {by_status['done']}/{len(tasks)} done ({pct}%) | Characters: {summary['characters']}")
        print("By status:     " + ", ".join(f"{k}={v}" for k, v in by_status.items()))
        print("By discipline: " + ", ".join(f"{k}={v}" for k, v in by_disc.items()))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    data = load_bible(Path(args.state_file))
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    title = str(data["meta"].get("title", "Game Design Bible"))
    safe_title = html.escape(title)
    data_json = json.dumps(data).replace("</", "<\\/")
    html_out = tpl.replace("__TITLE__", safe_title).replace("__DATA_JSON__", data_json)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_out, encoding="utf-8")
    res = {
        "status": "PASS",
        "output": str(out),
        "bytes": out.stat().st_size,
        "title": title,
        "tasks": len(data.get("tasks", [])),
        "characters": len(data.get("characters", [])),
    }
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Rendered Interactive Game Bible: {out} ({res['bytes']} bytes, {res['tasks']} tasks)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Initialize, update, summarize, and render an interactive HTML Game Design Bible & Tracker."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize a new Game Design Bible JSON file.")
    p_init.add_argument("state_file", help="Destination JSON file path.")
    p_init.add_argument("--title", required=True, help="Game title.")
    p_init.add_argument("--genre", default="Action RPG", help="Game genre/type.")
    p_init.add_argument("--platforms", nargs="+", default=["PC", "Web"], help="Target platforms.")
    p_init.add_argument("--engine", default="Godot", help="Target engine (Godot, Unity, Unreal, Phaser).")
    p_init.add_argument("--hook", default="", help="One-sentence high-concept hook.")
    p_init.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_init.set_defaults(func=cmd_init)

    p_char = sub.add_parser("add-character", help="Add a character to the Game Design Bible.")
    p_char.add_argument("state_file", help="Path to game bible JSON.")
    p_char.add_argument("--name", required=True, help="Character name.")
    p_char.add_argument("--role", default="NPC", help="Character role.")
    p_char.add_argument("--faction", default="Neutral", help="Character faction.")
    p_char.add_argument("--abilities", default="", help="Comma-separated abilities.")
    p_char.add_argument("--arc", default="", help="Character motivation or arc.")
    p_char.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_char.set_defaults(func=cmd_add_character)

    p_task = sub.add_parser("add-task", help="Add a phased production task.")
    p_task.add_argument("state_file", help="Path to game bible JSON.")
    p_task.add_argument("--phase", default="Vertical Slice", help="Milestone phase.")
    p_task.add_argument("--discipline", choices=VALID_DISCIPLINES, default="code", help="Task discipline.")
    p_task.add_argument("--priority", choices=VALID_PRIORITIES, default="P1", help="Priority.")
    p_task.add_argument("--title", required=True, help="Task title.")
    p_task.add_argument("--notes", default="", help="Optional notes.")
    p_task.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_task.set_defaults(func=cmd_add_task)

    p_upd = sub.add_parser("update-task", help="Update a task's status or notes.")
    p_upd.add_argument("state_file", help="Path to game bible JSON.")
    p_upd.add_argument("--id", required=True, help="Task ID (e.g., T-01).")
    p_upd.add_argument("--status", choices=VALID_STATUSES, default=None, help="New status.")
    p_upd.add_argument("--notes", default=None, help="Updated notes.")
    p_upd.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_upd.set_defaults(func=cmd_update_task)

    p_sum = sub.add_parser("summary", help="Print build progress summary.")
    p_sum.add_argument("state_file", help="Path to game bible JSON.")
    p_sum.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_sum.set_defaults(func=cmd_summary)

    p_ren = sub.add_parser("render", help="Render zero-CDN interactive HTML Game Design Bible & Tracker.")
    p_ren.add_argument("state_file", help="Path to game bible JSON.")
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
