"""Cross-platform launcher mapping short commands to .agents/skills/*/scripts/*.py."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _resolve_script(rel_script: str) -> Path:
    """Resolve script from current workspace .agents/skills first, then repo root."""
    cwd_candidate = Path.cwd() / ".agents" / "skills" / rel_script
    if cwd_candidate.is_file():
        return cwd_candidate
    repo_candidate = _REPO_ROOT / ".agents" / "skills" / rel_script
    if repo_candidate.is_file():
        return repo_candidate
    raise FileNotFoundError(
        f"Could not locate skill script '{rel_script}' in {Path.cwd() / '.agents' / 'skills'} "
        f"or { _REPO_ROOT / '.agents' / 'skills' }."
    )


def _default_skills_dir() -> str:
    cwd_skills = Path.cwd() / ".agents" / "skills"
    if cwd_skills.is_dir():
        return str(cwd_skills)
    return str(_REPO_ROOT / ".agents" / "skills")


def _has_positional_arg(argv: list[str]) -> bool:
    for arg in argv:
        if not arg.startswith("-"):
            return True
    return False


def _run_script(rel_script: str, default_args: list[str] | None = None) -> int:
    script_path = _resolve_script(rel_script)
    args = list(sys.argv[1:])
    if default_args and not _has_positional_arg(args) and "-h" not in args and "--help" not in args:
        args = [*default_args, *args]

    saved_argv = sys.argv
    sys.argv = [str(script_path), *args]
    try:
        runpy.run_path(str(script_path), run_name="__main__")
        return 0
    except SystemExit as exc:
        if exc.code is None:
            return 0
        if isinstance(exc.code, int):
            return exc.code
        print(exc.code, file=sys.stderr)
        return 1
    finally:
        sys.argv = saved_argv


def skill_vetter() -> int:
    skills_dir = _default_skills_dir()
    args = list(sys.argv[1:])
    defaults = [skills_dir]
    if not _has_positional_arg(args) and "--recursive" not in args:
        defaults.append("--recursive")
    return _run_script("skill-vetter/scripts/vet_skill.py", default_args=defaults)


def skill_budget_auditor() -> int:
    return _run_script(
        "skill-budget-auditor/scripts/audit_skills.py",
        default_args=[_default_skills_dir()],
    )


def code_security_reviewer() -> int:
    return _run_script("code-security-reviewer/scripts/scan_repo_security.py")


def mcp_manifest_check() -> int:
    return _run_script("mcp-server-builder/scripts/validate_mcp_manifest.py")


def frontend_arch_check() -> int:
    return _run_script("enterprise-frontend-architect/scripts/check_frontend_arch.py")


def api_readiness_check() -> int:
    return _run_script("enterprise-backend-api/scripts/check_api_readiness.py")


def migration_lint() -> int:
    return _run_script("enterprise-db-architect/scripts/lint_migrations.py")


def scrub_ai_footprints() -> int:
    return _run_script("prose-humanizer-scrubber/scripts/scrub_ai_footprints.py")


def media_probe() -> int:
    return _run_script("ffmpeg-video-editor/scripts/media_probe.py")


def srt_cut_planner() -> int:
    return _run_script("video-transcript-cuts/scripts/srt_cut_planner.py")


def video_storyboard() -> int:
    return _run_script("video-transcript-cuts/scripts/build_storyboard.py")


def playwright_verify() -> int:
    return _run_script("playwright-local-verify/scripts/verify_page.py")


def doc_forge() -> int:
    return _run_script("local-doc-forge/scripts/build_report.py")


def citation_check() -> int:
    return _run_script("citation-integrity-checker/scripts/check_citations.py")


def project_tracker() -> int:
    return _run_script("project-kickoff-orchestrator/scripts/project_tracker.py")


def project_report() -> int:
    return _run_script("project-kickoff-orchestrator/scripts/render_project_report.py")


def skill_finder() -> int:
    return _run_script("skill-finder/scripts/find_skills.py")


def game_studio() -> int:
    return _run_script("game-design-studio/scripts/game_studio.py")


def recommend_game_stack() -> int:
    return _run_script("cross-platform-game-stack/scripts/recommend_stack.py")


def montage_inspect() -> int:
    return _run_script("youtube-event-montage/scripts/inspect_media.py")


def montage_build() -> int:
    return _run_script("youtube-event-montage/scripts/build_montage.py")


def workforce_ops() -> int:
    return _run_script("digital-employee-workforce/scripts/workforce_ops.py")
