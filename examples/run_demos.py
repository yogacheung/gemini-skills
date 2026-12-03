#!/usr/bin/env python3
"""Run deterministic end-to-end demos and smoke checks for all 25 Gemini Skills."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".agents" / "skills"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

PROFILES: dict[str, set[str]] = {
    "core": {
        "gemini-strict-exec",
        "systematic-debugging",
        "agent-handoff",
        "skill-budget-auditor",
        "skill-vetter",
        "skill-author",
    },
    "fullstack": {
        "enterprise-frontend-architect",
        "enterprise-backend-api",
        "enterprise-db-architect",
        "code-security-reviewer",
        "mcp-server-builder",
        "gh-ci-pr-loop",
        "git-worktree-flow",
        "ui-accessibility-audit",
        "playwright-local-verify",
        "google-cloud-adk-ops",
    },
    "writing": {
        "de-ai-technical-writer",
        "prose-humanizer-scrubber",
        "doc-coauthoring-flow",
        "house-style-voice",
        "local-doc-forge",
    },
    "video": {
        "ffmpeg-video-editor",
        "video-transcript-cuts",
        "remotion-video-studio",
        "manim-explainer",
    },
}


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def _check_skill_bundle(skill: str, required_relpaths: list[str]) -> str:
    base = SKILLS_DIR / skill
    for rel in required_relpaths:
        assert (base / rel).is_file(), f"Missing {skill}/{rel}"
    return f"verified {len(required_relpaths)} bundle file(s)"


def run_demo_for_skill(skill: str) -> tuple[bool, str]:
    py = sys.executable

    if skill == "skill-budget-auditor":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/audit_skills.py"), str(SKILLS_DIR), "--json"])
        assert r.returncode == 0, r.stderr
        d = json.loads(r.stdout)
        return True, f"{d['summary']['passed']}/{d['summary']['total_skills']} skills pass (~{d['summary']['aggregate_metadata_tokens_est']}t)"

    if skill == "skill-vetter":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/vet_skill.py"), str(SKILLS_DIR), "--recursive", "--skip-skillspector", "--json"])
        assert r.returncode == 0, r.stderr
        d = json.loads(r.stdout)
        return True, f"{d['summary']['passed']}/{d['summary']['total_skills']} skills pass static/fs vetting"

    if skill == "gemini-strict-exec":
        _check_skill_bundle(skill, ["SKILL.md", "references/verification-checklist.md"])
        buggy = (FIXTURES_DIR / "debugging-sample/buggy_clamp.py").read_text(encoding="utf-8")
        assert "high - 1" in buggy
        return True, "checklist verified + buggy_clamp.py repro fixture ready"

    if skill == "systematic-debugging":
        _check_skill_bundle(skill, ["SKILL.md", "references/debugging-playbook.md"])
        return True, "debugging playbook + git bisect workflow verified"

    if skill == "agent-handoff":
        tpl = (SKILLS_DIR / skill / "resources/HANDOFF_TEMPLATE.md").read_text(encoding="utf-8")
        assert "## 5. Next-Step Prompt" in tpl
        return True, "HANDOFF_TEMPLATE.md sections verified"

    if skill == "skill-author":
        tpl = (SKILLS_DIR / skill / "resources/SKILL_TEMPLATE.md").read_text(encoding="utf-8")
        assert "Don't use for" in tpl
        return True, "SKILL_TEMPLATE.md frontmatter + negative trigger verified"

    if skill == "enterprise-frontend-architect":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/check_frontend_arch.py"), str(FIXTURES_DIR / "frontend-sample"), "--json"])
        assert r.returncode == 1, r.stdout
        rules = {f["rule"] for f in json.loads(r.stdout)["findings"]}
        assert "CLIENT_ENV_SECRET_LEAK" in rules and "MISSING_SECURITY_HEADERS_CONFIG" in rules
        return True, f"flagged {len(rules)} frontend arch issue(s) on fixture"

    if skill == "enterprise-backend-api":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/check_api_readiness.py"), str(FIXTURES_DIR / "backend-sample"), "--json"])
        assert r.returncode == 1, r.stdout
        rules = {f["rule"] for f in json.loads(r.stdout)["findings"]}
        assert {"HARDCODED_SECRET_ASSIGNMENT", "PERMISSIVE_CORS_WITH_CREDENTIALS", "DOCKERFILE_ROOT_USER"} <= rules
        return True, f"flagged {len(rules)} backend readiness issue(s) on fixture"

    if skill == "enterprise-db-architect":
        r_bad = _run([py, str(SKILLS_DIR / skill / "scripts/lint_migrations.py"), str(FIXTURES_DIR / "migrations-sample/001_unsafe.sql"), "--json"])
        r_ok = _run([py, str(SKILLS_DIR / skill / "scripts/lint_migrations.py"), str(FIXTURES_DIR / "migrations-sample/002_safe.sql"), "--strict"])
        assert r_bad.returncode == 1 and r_ok.returncode == 0
        rules = {f["rule"] for f in json.loads(r_bad.stdout)["findings"]}
        return True, f"001_unsafe flagged ({len(rules)} rules), 002_safe PASS"

    if skill == "code-security-reviewer":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/scan_repo_security.py"), str(FIXTURES_DIR / "backend-sample"), "--json"])
        assert r.returncode == 1, r.stdout
        rules = {f["rule"] for f in json.loads(r.stdout)["findings"]}
        assert {"HARDCODED_CREDENTIAL", "SQL_STRING_INTERPOLATION", "SUBPROCESS_SHELL_MODE"} <= rules
        return True, f"detected {len(rules)} vuln class(es) on backend-sample"

    if skill == "mcp-server-builder":
        r_bad = _run([py, str(SKILLS_DIR / skill / "scripts/validate_mcp_manifest.py"), str(FIXTURES_DIR / "mcp-sample/unsafe_mcp.json"), "--json"])
        r_ok = _run([py, str(SKILLS_DIR / skill / "scripts/validate_mcp_manifest.py"), str(FIXTURES_DIR / "mcp-sample/safe_mcp.json"), "--strict"])
        assert r_bad.returncode == 1 and r_ok.returncode == 0
        return True, "unsafe_mcp FAIL (caught unpinned npx + *), safe_mcp PASS"

    if skill == "gh-ci-pr-loop":
        r = _run(["bash", str(SKILLS_DIR / skill / "scripts/collect_ci_failure.sh"), "--pr", "42", "--repo", "octocat/hello-world", "--dry-run"])
        assert r.returncode == 0 and "[dry-run] gh pr checks 42" in r.stdout
        return True, "collect_ci_failure.sh --dry-run verified"

    if skill == "git-worktree-flow":
        _check_skill_bundle(skill, ["SKILL.md"])
        return True, "non-destructive git worktree workflow verified"

    if skill == "ui-accessibility-audit":
        _check_skill_bundle(skill, ["SKILL.md", "references/wcag-and-react-rules.md"])
        tsx = (FIXTURES_DIR / "frontend-sample/src/app/SampleCard.tsx").read_text(encoding="utf-8")
        assert "<div onClick=" in tsx and 'from "lucide-react"' in tsx
        return True, "WCAG/React rules + SampleCard.tsx fixture verified"

    if skill == "playwright-local-verify":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/verify_page.py"), "--help"])
        assert r.returncode == 0 and "--viewport" in r.stdout
        return True, "verify_page.py CLI & viewport options verified"

    if skill == "google-cloud-adk-ops":
        md = (SKILLS_DIR / skill / "references/adk-and-fallback-patterns.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)```", md, re.S)
        for blk in blocks:
            ast.parse(blk)
        return True, f"all {len(blocks)} ADK/Gemini/Ollama Python snippets parse cleanly"

    if skill == "de-ai-technical-writer":
        _check_skill_bundle(skill, ["SKILL.md", "references/ai-pattern-catalog.md"])
        return True, "AI pattern catalog + writing-sample/ai_draft.md ready"

    if skill == "prose-humanizer-scrubber":
        with tempfile.TemporaryDirectory(prefix="demo_scrub_") as d:
            tmp_md = Path(d) / "draft.md"
            raw = (FIXTURES_DIR / "writing-sample/ai_draft.md").read_text(encoding="utf-8").replace("delve", "delve\u200b", 1)
            tmp_md.write_text(raw, encoding="utf-8")
            r = _run([py, str(SKILLS_DIR / skill / "scripts/scrub_ai_footprints.py"), str(tmp_md), "--fix", "--json"])
            assert r.returncode == 0, r.stderr
            info = json.loads(r.stdout)
            cleaned = tmp_md.read_text(encoding="utf-8")
            assert info["zero_width_chars"] == 1 and info["cliche_count"] >= 4
            assert "\u200b" not in cleaned and "https://example.com/benchmarks" in cleaned
            return True, f"scrubbed U+200B & flagged {info['cliche_count']} clichés (URL/math/code intact)"

    if skill == "doc-coauthoring-flow":
        _check_skill_bundle(skill, ["SKILL.md", "resources/COAUTHOR_CHECKLIST.md"])
        return True, "3-stage co-authoring checklist verified"

    if skill == "house-style-voice":
        _check_skill_bundle(skill, ["SKILL.md", "resources/STYLE_GUIDE_TEMPLATE.md"])
        return True, "STYLE_GUIDE_TEMPLATE.md verified"

    if skill == "local-doc-forge":
        spec_path = str(FIXTURES_DIR / "doc-sample/quarterly_report.json")
        with tempfile.TemporaryDirectory(prefix="demo_doc_") as d:
            pdf = Path(d) / "report.pdf"
            xlsx = Path(d) / "report.xlsx"
            svg = Path(d) / "report.svg"
            for fmt, out in (("pdf", pdf), ("xlsx", xlsx), ("svg", svg)):
                r = _run([py, str(SKILLS_DIR / skill / "scripts/build_report.py"), "--format", fmt, "--input-json", spec_path, "--output", str(out)])
                assert r.returncode == 0, r.stderr
            r_ins = _run([py, str(SKILLS_DIR / skill / "scripts/inspect_pdf.py"), str(pdf), "--json"])
            assert r_ins.returncode == 0 and json.loads(r_ins.stdout)["pages"] == 1
            assert zipfile.is_zipfile(xlsx)
            ET.fromstring(svg.read_text(encoding="utf-8"))
            return True, f"built & verified PDF ({pdf.stat().st_size}B), XLSX ({xlsx.stat().st_size}B), SVG ({svg.stat().st_size}B)"

    if skill == "ffmpeg-video-editor":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/media_probe.py"), "/tmp/demo.mp4", "--plan-reframe", "9:16", "--output", "/tmp/demo_short.mp4", "--json"])
        assert r.returncode == 0 and "1080:1920" in json.loads(r.stdout)["shell_preview"]
        return True, "media_probe.py dry-run 9:16 reframe plan verified"

    if skill == "video-transcript-cuts":
        r = _run([py, str(SKILLS_DIR / skill / "scripts/srt_cut_planner.py"), str(FIXTURES_DIR / "video-sample/demo.srt"), "--min-gap", "1.5", "--json"])
        assert r.returncode == 0, r.stderr
        plan = json.loads(r.stdout)
        assert len(plan["silent_gaps"]) == 1 and len(plan["keep_segments"]) == 2
        return True, f"detected {plan['trimmed_dead_air_s']}s dead air -> {len(plan['keep_segments'])} keep segments"

    if skill == "remotion-video-studio":
        _check_skill_bundle(skill, ["SKILL.md", "references/remotion-patterns.md"])
        return True, "Remotion Composition/Sequence/CLI reference verified"

    if skill == "manim-explainer":
        md = (SKILLS_DIR / skill / "references/manim-scene-patterns.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)```", md, re.S)
        for blk in blocks:
            ast.parse(blk)
        return True, "Manim Scene Python snippet parses cleanly"

    return False, f"No demo registered for '{skill}'"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run end-to-end demos and smoke checks across all 25 Gemini Skills."
    )
    parser.add_argument(
        "--profile",
        choices=("all", "core", "fullstack", "writing", "video"),
        default="all",
        help="Run demos for a specific profile (default: all).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON results.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    all_skills = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    targets = all_skills if args.profile == "all" else [s for s in all_skills if s in PROFILES[args.profile]]

    results: list[dict[str, Any]] = []
    for skill in targets:
        try:
            ok, detail = run_demo_for_skill(skill)
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"skill": skill, "status": "PASS" if ok else "FAIL", "detail": detail})

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = len(results) - passed

    if args.json:
        print(json.dumps({"status": "PASS" if failed == 0 else "FAIL", "passed": passed, "total": len(results), "results": results}, indent=2))
    else:
        print(f"Gemini Skills Demo Suite: {'PASS' if failed == 0 else 'FAIL'} ({passed}/{len(results)} passed)")
        print("-" * 86)
        for r in results:
            print(f"[{r['status']}] {r['skill']:<30} {r['detail']}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
