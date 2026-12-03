# Examples & Live Demos

This directory holds runnable fixtures and a one-command demo runner covering all **25 skills** in this repository.

> **Why top-level `examples/` instead of inside `.agents/skills/`?**
> Several demo fixtures are *intentionally vulnerable* (hardcoded secrets, SQL interpolation, root Dockerfiles, `DROP COLUMN`, unpinned `npx` manifests, and AI clichés). Keeping them in top-level `examples/` prevents false positives during `skill-vetter` / NVIDIA SkillSpector scans and keeps user plugin installs (`gemini-skills install`, `npx skills add`) lightweight.

## Run All 25 Skill Demos Locally

```bash
# Run all 25 demos (~1–2 seconds, zero external dependencies, leaves no stray files)
python3 examples/run_demos.py

# Filter by profile or emit JSON
python3 examples/run_demos.py --profile fullstack
python3 examples/run_demos.py --json
```

---

## Demo Cookbook by Profile

### Core (`core`)

| Skill | Sample Prompt | Fixture / Command | Expected Result |
| :--- | :--- | :--- | :--- |
| `gemini-strict-exec` | `Use /gemini-strict-exec to fix the off-by-one bug in examples/fixtures/debugging-sample/buggy_clamp.py` | [`buggy_clamp.py`](./fixtures/debugging-sample/buggy_clamp.py) | Writes failing test first (`clamp(10, 0, 10) == 10`), applies 1-line fix, cites passing test output |
| `systematic-debugging` | `Use /systematic-debugging to isolate why clamp() fails at the upper bound` | [`buggy_clamp.py`](./fixtures/debugging-sample/buggy_clamp.py) | Forms falsifiable hypothesis before editing and locks in regression test |
| `agent-handoff` | `Run /agent-handoff to summarize current work for a fresh Claude Code session` | `HANDOFF_TEMPLATE.md` | Writes compact `HANDOFF.md` (<150 lines) with file paths, exit codes, and next-step prompt |
| `skill-budget-auditor` | `Run /skill-budget-auditor on .agents/skills/` | `skill-budget-auditor` | Reports `25/25 PASS`, `~2,709 / 20,000 tokens (13.54%)` |
| `skill-vetter` | `Run /skill-vetter on .agents/skills/` | `skill-vetter` | Reports `25/25 PASS`, `0` critical/high findings |
| `skill-author` | `Use /skill-author to scaffold a new terraform-plan-review skill` | `SKILL_TEMPLATE.md` | Creates spec-compliant `SKILL.md` with negative trigger and runs audit/vet gates |

### Full-Stack, AppSec, CI & Google Cloud (`fullstack`)

| Skill | Sample Prompt | Fixture / Command | Expected Result |
| :--- | :--- | :--- | :--- |
| `enterprise-frontend-architect` | `Run /enterprise-frontend-architect on examples/fixtures/frontend-sample` | `frontend-arch-check examples/fixtures/frontend-sample` | Flags `CLIENT_ENV_SECRET_LEAK` (`NEXT_PUBLIC_API_SECRET`), missing CSP headers, and missing `error.tsx`/`loading.tsx` |
| `enterprise-backend-api` | `Run /enterprise-backend-api on examples/fixtures/backend-sample` | `api-readiness-check examples/fixtures/backend-sample` | Flags hardcoded `api_key`, wildcard CORS + credentials, missing `/healthz`/`/readyz`, and root `Dockerfile` |
| `enterprise-db-architect` | `Run /enterprise-db-architect on examples/fixtures/migrations-sample` | `migration-lint examples/fixtures/migrations-sample` | Flags `DROP COLUMN`, `ALTER COLUMN TYPE`, non-`CONCURRENTLY` index in `001_unsafe.sql`; passes `002_safe.sql` |
| `code-security-reviewer` | `Run /code-security-reviewer on examples/fixtures/backend-sample` | `code-security-reviewer examples/fixtures/backend-sample` | Flags hardcoded secret, f-string SQL interpolation, and subprocess shell mode with `file:line` |
| `mcp-server-builder` | `Validate examples/fixtures/mcp-sample/unsafe_mcp.json with /mcp-server-builder` | `mcp-manifest-check examples/fixtures/mcp-sample/unsafe_mcp.json` | Flags unpinned `npx`, `/` root scope, `*` permission, hardcoded env secret, missing tool schema; passes `safe_mcp.json` |
| `gh-ci-pr-loop` | `Use /gh-ci-pr-loop to preview PR #42 checks in octocat/hello-world` | `bash .agents/skills/gh-ci-pr-loop/scripts/collect_ci_failure.sh --pr 42 --repo octocat/hello-world --dry-run` | Prints read-only `gh pr checks` and `gh api` review comment commands |
| `git-worktree-flow` | `Use /git-worktree-flow to start an isolated feature branch for auth-cleanup` | Sibling worktree flow | Creates sibling worktree outside repo, checks clean test baseline, uses non-destructive cleanup |
| `ui-accessibility-audit` | `Run /ui-accessibility-audit on examples/fixtures/frontend-sample/src/app/SampleCard.tsx` | [`SampleCard.tsx`](./fixtures/frontend-sample/src/app/SampleCard.tsx) | Flags `PERF-BARREL` (`lucide-react`), `A11Y-SEM` (`<div onClick>`), and `A11Y-FOCUS` (`outline-none`) with `file:line` |
| `playwright-local-verify` | `Run /playwright-local-verify against http://127.0.0.1:8000 on desktop and mobile` | `playwright-verify --url http://127.0.0.1:8000 --viewport 1440x900 --screenshot /tmp/desktop.png` | Captures full-page PNG and asserts HTTP `< 400` and `0` console/page errors |
| `google-cloud-adk-ops` | `Use /google-cloud-adk-ops to add Gemini Context Caching with local Ollama fallback` | `adk-and-fallback-patterns.md` | Generates typed `google-genai` cache + `429`/`5xx` Ollama fallback router |

### Writing, Style & Local Documents (`writing`)

| Skill | Sample Prompt | Fixture / Command | Expected Result |
| :--- | :--- | :--- | :--- |
| `de-ai-technical-writer` | `Use /de-ai-technical-writer on examples/fixtures/writing-sample/ai_draft.md` | [`ai_draft.md`](./fixtures/writing-sample/ai_draft.md) | Removes AI transitions/clichés while preserving `v7.2`, `42%`, `$p_{99}$`, code block, and URL |
| `prose-humanizer-scrubber` | `Run /prose-humanizer-scrubber on examples/fixtures/writing-sample/ai_draft.md` | `scrub-ai-footprints examples/fixtures/writing-sample/ai_draft.md --json` | Detects/scrubs invisible Unicode, flags clichés/em-dashes, leaves code, math, and URLs untouched |
| `doc-coauthoring-flow` | `Use /doc-coauthoring-flow to draft a Q4 incident postmortem spec` | `COAUTHOR_CHECKLIST.md` | Runs context lock → section-by-section diff edits → fresh-reader check |
| `house-style-voice` | `Rewrite this PR review comment using /house-style-voice` | `STYLE_GUIDE_TEMPLATE.md` | Replaces corporate/bot padding with direct `blocking:`/`suggestion:` teammate tone |
| `local-doc-forge` | `Use /local-doc-forge to build PDF, XLSX, and SVG from quarterly_report.json` | `doc-forge --format pdf --input-json examples/fixtures/doc-sample/quarterly_report.json --output /tmp/report.pdf` | Generates valid PDF/XLSX/SVG locally and verifies PDF pages/text via `inspect_pdf.py` |

### Video, Motion Graphics & Explainers (`video`)

| Skill | Sample Prompt | Fixture / Command | Expected Result |
| :--- | :--- | :--- | :--- |
| `ffmpeg-video-editor` | `Use /ffmpeg-video-editor to plan a 9:16 Shorts reframe for /tmp/demo.mp4` | `media-probe /tmp/demo.mp4 --plan-reframe 9:16 --output /tmp/short.mp4` | Emits safe dry-run `ffmpeg` `1080:1920` crop+scale command without overwriting input |
| `video-transcript-cuts` | `Run /video-transcript-cuts on examples/fixtures/video-sample/demo.srt` | `srt-cut-planner examples/fixtures/video-sample/demo.srt --min-gap 1.5` | Detects 4.5s silent gap (`00:00:07.000 -> 00:00:11.500`), computes WPM, emits 2 keep segments |
| `remotion-video-studio` | `Use /remotion-video-studio to scaffold a 6-second 1080p release intro` | `remotion-patterns.md` | Creates `<Composition>`, `spring`/`interpolate` frame animation, and gated render commands |
| `manim-explainer` | `Use /manim-explainer to animate scaled dot-product attention synced to narration` | `manim-scene-patterns.md` | Creates `MathTex` + `TransformMatchingTex` scene rendered to `--media_dir /tmp/manim_media` |
