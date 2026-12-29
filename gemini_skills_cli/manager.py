#!/usr/bin/env python3
"""Unified one-command skill & plugin manager for Antigravity, Claude Code, and OpenAI Codex."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SKILLS_SRC = _REPO_ROOT / ".agents" / "skills"
_PLUGIN_JSON_SRC = _REPO_ROOT / "plugin.json"

PROFILES: dict[str, tuple[str, list[str]]] = {
    "core": (
        "Core intake, reliability, codebase knowledge graph, debugging, eval harnesses, handoff, local quota fallback, workforce, and skill security/budget guardrails",
        [
            "grill-me",
            "project-kickoff-orchestrator",
            "digital-employee-workforce",
            "gemini-strict-exec",
            "systematic-debugging",
            "codebase-graphify",
            "eval-harness-forge",
            "agent-handoff",
            "local-ai-quota-fallback",
            "skill-budget-auditor",
            "skill-vetter",
            "skill-finder",
            "skill-author",
        ],
    ),
    "fullstack": (
        "Enterprise frontend/backend/DB architecture, reverse-API compiler, AppSec/malware scanning, MCP, CI, worktrees, WCAG, Playwright, and GCP/ADK",
        [
            "enterprise-frontend-architect",
            "enterprise-backend-api",
            "enterprise-db-architect",
            "reverse-api-forge",
            "code-security-reviewer",
            "mcp-server-builder",
            "gh-ci-pr-loop",
            "git-worktree-flow",
            "craft-web-design",
            "ui-accessibility-audit",
            "playwright-local-verify",
            "google-cloud-adk-ops",
        ],
    ),
    "gamedev": (
        "Game design bible & level/visuals/feel craft, cross-platform engines, HTML5 web game loop & playtest, arena shooters, and Agent Sprite Forge / 2D sprite animation",
        [
            "game-design-studio",
            "cross-platform-game-stack",
            "web-game-workflow",
            "arena-shooter-craft",
            "desktop-sprite-animator",
        ],
    ),
    "writing": (
        "Unified prose humanizer/technical de-AI/house-style scrubber, doc co-authoring, citation checks, interactive study visuals, and local docs",
        [
            "prose-humanizer-scrubber",
            "doc-coauthoring-flow",
            "citation-integrity-checker",
            "study-visual-forge",
            "local-doc-forge",
        ],
    ),
    "video": (
        "FFmpeg editing, SRT/VTT cut planning, Remotion motion graphics, Manim explainers, code-driven 3D/2D video, comic-to-anime video, 9:16 Reels, isometric machines & exploded views, and YouTube montages",
        [
            "ffmpeg-video-editor",
            "video-transcript-cuts",
            "remotion-video-studio",
            "manim-explainer",
            "nano-code2video",
            "comic-to-anime-video",
            "social-reel-engine",
            "iso-mechanica",
            "youtube-event-montage",
        ],
    ),
}


def _discover_available_skills() -> dict[str, dict[str, Any]]:
    skills: dict[str, dict[str, Any]] = {}
    if not _SKILLS_SRC.is_dir():
        return skills
    for entry in sorted(_SKILLS_SRC.iterdir(), key=lambda p: p.name):
        skill_md = entry / "SKILL.md"
        if not entry.is_dir() or not skill_md.is_file():
            continue
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        desc = ""
        for line in text.splitlines():
            if line.startswith("description:"):
                desc = line.split(":", 1)[1].strip().strip('"').strip("'")
                break
        meta_tokens = math.ceil((len(entry.name) + len(str(skill_md)) + len(desc) + 20) / 4)
        profile_name = "other"
        for pname, (_, members) in PROFILES.items():
            if entry.name in members:
                profile_name = pname
                break
        skills[entry.name] = {
            "name": entry.name,
            "path": entry,
            "profile": profile_name,
            "description": desc,
            "meta_tokens_est": meta_tokens,
        }
    return skills


def _resolve_target_dir(target: str, is_global: bool, workspace: Path) -> tuple[Path, bool]:
    """Return (skills_dest_dir, is_antigravity_plugin)."""
    home = Path.home()
    if target == "antigravity-plugin":
        return home / ".gemini" / "config" / "plugins" / "gemini-skills" / "skills", True
    if target == "antigravity":
        if is_global:
            return home / ".gemini" / "config" / "skills", False
        return workspace / ".agents" / "skills", False
    if target == "claude":
        if is_global:
            return home / ".claude" / "skills", False
        return workspace / ".claude" / "skills", False
    if target == "codex":
        if is_global:
            return home / ".agents" / "skills", False
        return workspace / ".agents" / "skills", False
    raise ValueError(f"Unsupported target: {target}")


def _resolve_selected_skills(
    available: dict[str, dict[str, Any]],
    names: list[str],
    profiles: list[str],
    install_all: bool,
) -> list[str]:
    if install_all:
        return sorted(available.keys())
    selected: list[str] = []
    for p in profiles:
        if p == "all":
            return sorted(available.keys())
        if p not in PROFILES:
            raise ValueError(f"Unknown profile '{p}'. Available: {', '.join(PROFILES)}, all")
        for s in PROFILES[p][1]:
            if s in available and s not in selected:
                selected.append(s)
    for n in names:
        if n not in available:
            raise ValueError(f"Unknown skill '{n}'. Run 'gemini-skills list' to view available skills.")
        if n not in selected:
            selected.append(n)
    if not selected:
        raise ValueError("Specify skill names, --profile <name>, or --all.")
    return selected


def cmd_list(args: argparse.Namespace) -> int:
    available = _discover_available_skills()
    if args.profile and args.profile != "all":
        if args.profile not in PROFILES:
            print(f"ERROR: Unknown profile '{args.profile}'.", file=sys.stderr)
            return 2
        allowed = set(PROFILES[args.profile][1])
        items = [v for k, v in available.items() if k in allowed]
    else:
        items = list(available.values())

    total_tokens = sum(i["meta_tokens_est"] for i in items)
    if args.json:
        out = [
            {
                "name": i["name"],
                "profile": i["profile"],
                "meta_tokens_est": i["meta_tokens_est"],
                "description": i["description"],
            }
            for i in items
        ]
        print(json.dumps({"count": len(out), "total_meta_tokens_est": total_tokens, "skills": out}, indent=2))
        return 0

    print(f"Gemini Skills Catalog ({len(items)} skills, ~{total_tokens:,} tokens / 20,000 budget)")
    print("-" * 76)
    for i in items:
        short_desc = i["description"][:88] + ("..." if len(i["description"]) > 88 else "")
        print(f"  /{i['name']:<29} [{i['profile']:<9}] (~{i['meta_tokens_est']:>3}t)  {short_desc}")
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    available = _discover_available_skills()
    rows = []
    for pname, (desc, members) in PROFILES.items():
        tokens = sum(available[m]["meta_tokens_est"] for m in members if m in available)
        rows.append({"profile": pname, "count": len(members), "meta_tokens_est": tokens, "description": desc, "skills": members})
    if args.json:
        print(json.dumps({"profiles": rows}, indent=2))
        return 0
    print("Curated Skill Profiles (install with: gemini-skills install --profile <name>)")
    print("-" * 76)
    for r in rows:
        print(f"  {r['profile']:<10} ({r['count']:>2} skills, ~{r['meta_tokens_est']:>4}t) - {r['description']}")
    all_tokens = sum(v["meta_tokens_est"] for v in available.values())
    print(f"  {'all':<10} ({len(available):>2} skills, ~{all_tokens:>4}t) - Complete suite of all available skills")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    available = _discover_available_skills()
    try:
        selected = _resolve_selected_skills(available, args.skills, args.profile or [], args.all)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    workspace = Path(args.workspace).resolve()
    dest_dir, is_plugin = _resolve_target_dir(args.target, args.is_global, workspace)
    total_tokens = sum(available[s]["meta_tokens_est"] for s in selected)

    actions: list[dict[str, str]] = []
    if not args.dry_run:
        dest_dir.mkdir(parents=True, exist_ok=True)
        if is_plugin and _PLUGIN_JSON_SRC.is_file():
            shutil.copy2(_PLUGIN_JSON_SRC, dest_dir.parent / "plugin.json")

    for name in selected:
        src = available[name]["path"]
        dst = dest_dir / name
        if src.resolve() == dst.resolve():
            actions.append({"skill": name, "action": "skip-same-path", "dest": str(dst)})
            continue
        mode = "symlink" if args.symlink else "copy"
        actions.append({"skill": name, "action": mode, "dest": str(dst)})
        if args.dry_run:
            continue
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
        if args.symlink:
            dst.symlink_to(src.resolve())
        else:
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))

    payload = {
        "status": "PASS",
        "dry_run": args.dry_run,
        "target": args.target,
        "destination": str(dest_dir.parent if is_plugin else dest_dir),
        "installed_count": len(selected),
        "meta_tokens_est": total_tokens,
        "actions": actions,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        prefix = "[dry-run] " if args.dry_run else ""
        print(
            f"{prefix}Installed {len(selected)} skill(s) -> {payload['destination']} "
            f"(~{total_tokens:,} tokens / 20,000 budget)"
        )
        if is_plugin and not args.dry_run:
            print("  Plugin manifest synced: plugin.json (manage in Antigravity Customizations)")
        elif not args.dry_run:
            print("  Tip: run '/skills reload' if you are inside an active CLI session.")
    return 0


def cmd_uninstall(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    dest_dir, is_plugin = _resolve_target_dir(args.target, args.is_global, workspace)
    removed: list[str] = []

    if is_plugin and args.all:
        plugin_root = dest_dir.parent
        if plugin_root.exists():
            if not args.dry_run:
                shutil.rmtree(plugin_root)
            removed.append(str(plugin_root))
    else:
        targets = (
            [p.name for p in sorted(dest_dir.iterdir())] if (args.all and dest_dir.is_dir()) else args.skills
        )
        for name in targets:
            item = dest_dir / name
            if not item.exists() and not item.is_symlink():
                continue
            if not args.dry_run:
                if item.is_symlink() or item.is_file():
                    item.unlink()
                else:
                    shutil.rmtree(item)
            removed.append(name)

    if args.json:
        print(json.dumps({"status": "PASS", "dry_run": args.dry_run, "removed": removed}, indent=2))
    else:
        prefix = "[dry-run] " if args.dry_run else ""
        print(f"{prefix}Removed {len(removed)} item(s) from {dest_dir.parent if is_plugin else dest_dir}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    home = Path.home()
    locations = {
        "workspace_antigravity_codex": workspace / ".agents" / "skills",
        "workspace_claude": workspace / ".claude" / "skills",
        "global_antigravity_plugin": home / ".gemini" / "config" / "plugins" / "gemini-skills" / "skills",
        "global_antigravity_skills": home / ".gemini" / "config" / "skills",
        "global_claude_skills": home / ".claude" / "skills",
        "global_codex_skills": home / ".agents" / "skills",
    }
    report: dict[str, Any] = {}
    for label, path in locations.items():
        if path.is_dir():
            names = sorted(
                p.name for p in path.iterdir() if not p.name.startswith(".") and (p / "SKILL.md").is_file()
            )
        else:
            names = []
        report[label] = {"path": str(path), "count": len(names), "skills": names}

    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    print("Installed Skills Status")
    print("-" * 76)
    for label, info in report.items():
        print(f"  {label:<28} {info['count']:>2} skill(s)  ({info['path']})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gemini-skills",
        description=(
            "One-command installer & manager for gemini-skills across Google Antigravity "
            "(plugin bundle or skills), Claude Code, and OpenAI Codex."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List available skills with token estimates.")
    p_list.add_argument("--profile", default=None, help="Filter by profile (core, fullstack, writing, video, all).")
    p_list.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_list.set_defaults(func=cmd_list)

    p_prof = sub.add_parser("profiles", help="Show curated skill bundles and token budgets.")
    p_prof.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_prof.set_defaults(func=cmd_profiles)

    p_inst = sub.add_parser("install", help="Install skills or curated profiles into a target agent.")
    p_inst.add_argument("skills", nargs="*", help="Specific skill names to install.")
    p_inst.add_argument("--profile", "-p", action="append", help="Install a curated profile (repeatable).")
    p_inst.add_argument("--all", action="store_true", help="Install all skills.")
    p_inst.add_argument(
        "--target",
        "-t",
        choices=("antigravity-plugin", "antigravity", "claude", "codex"),
        default="antigravity",
        help="Target agent layout (default: antigravity).",
    )
    p_inst.add_argument("--global", "-g", dest="is_global", action="store_true", help="Install into user home directory.")
    p_inst.add_argument("--symlink", action="store_true", help="Symlink skills from this repo instead of copying.")
    p_inst.add_argument("--workspace", default=".", help="Workspace root for project-local installs (default: .).")
    p_inst.add_argument("--dry-run", action="store_true", help="Preview install actions without writing files.")
    p_inst.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_inst.set_defaults(func=cmd_install)

    p_un = sub.add_parser("uninstall", help="Remove installed skills or the global Antigravity plugin.")
    p_un.add_argument("skills", nargs="*", help="Specific skill names to remove.")
    p_un.add_argument("--all", action="store_true", help="Remove all installed skills (or full plugin bundle).")
    p_un.add_argument(
        "--target",
        "-t",
        choices=("antigravity-plugin", "antigravity", "claude", "codex"),
        default="antigravity",
        help="Target agent layout (default: antigravity).",
    )
    p_un.add_argument("--global", "-g", dest="is_global", action="store_true", help="Remove from user home directory.")
    p_un.add_argument("--workspace", default=".", help="Workspace root for project-local uninstalls.")
    p_un.add_argument("--dry-run", action="store_true", help="Preview removals without deleting files.")
    p_un.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_un.set_defaults(func=cmd_uninstall)

    p_st = sub.add_parser("status", help="Show installed skill counts across Antigravity, Claude Code, and Codex.")
    p_st.add_argument("--workspace", default=".", help="Workspace root to inspect (default: .).")
    p_st.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_st.set_defaults(func=cmd_status)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
