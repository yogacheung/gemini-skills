# Gemini Skills

**44 security-vetted [Agent Skills](https://agentskills.io/home)** engineered for **Google Antigravity** (App, CLI, and IDE) and **Gemini**, with native plugin/marketplace support for **Claude Code** and **OpenAI Codex**.

> **44 skills** · **~5,232 tokens** (~26.16% of Antigravity's 20K customization budget) · **0 critical/high** security or malware findings · **Zero** Python runtime dependencies

[Quick-Pick Router](#quick-pick-router) · [Quick Start](#quick-start) · [Curated Profiles](#curated-profiles) · [Skill Catalog](#skill-catalog) · [Live Demos](#examples--live-demos) · [CLI Commands](#cli-commands) · [Security & Verification](#security--verification)

---

## Quick-Pick Router

| What You Want to Do | Best Skill(s) |
| :--- | :--- |
| Fix a bug or edit code cleanly without scope creep | `gemini-strict-exec` · `systematic-debugging` |
| Map a medium/large repo's callers, god nodes & blast radius (0 LLM tokens) | `codebase-graphify` |
| Kick off a multi-phase project or run a Digital Employee team | `project-kickoff-orchestrator` · `digital-employee-workforce` |
| Scan code/skills for vulnerabilities, secrets & virus/malware files | `code-security-reviewer` · `skill-vetter` |
| Build a golden-case eval harness for prompts, RAG, or agents | `eval-harness-forge` |
| Turn a browser HAR capture into OpenAPI 3.1 + typed client | `reverse-api-forge` |
| Explain any system interactively as an isometric machine + Exploded View | `iso-mechanica` |
| Create interactive Mind Maps, 3D Flash Cards (Anki CSV) & Cheat Sheets | `study-visual-forge` |
| Build a game (design bible, level/feel craft, sprites, loop, playtest) | `game-design-studio` · `web-game-workflow` · `desktop-sprite-animator` |
| Produce code-driven 3D/2D videos, 9:16 Reels, or YouTube montages | `nano-code2video` · `social-reel-engine` · `youtube-event-montage` |

---

## Why This Suite?

Most community skill repos are raw prompt ports that ignore Antigravity's runtime limits and Gemini's execution habits. Every skill here is built around four rules:

- **Lean token budget**: Every `SKILL.md` stays compact (~1.5–7.2 KB); all 43 combined consume ~23.57% of Antigravity's 20,000-token customization pool.
- **Explicit negative triggers**: Every description declares `"Don't use for..."` boundaries so neighboring skills don't misfire.
- **Deterministic scripts over prompt bloat**: Auditing, linting, PDF/XLSX/SVG generation, Playwright checks, and media probing run via local `--help`-documented scripts.
- **Layered security vetting**: Every skill is scanned for hidden dotfiles, escaping symlinks, unsafe shell/credential patterns, NVIDIA SkillSpector rules, and local Ollama semantic review.

---

## Quick Start

Pick the workflow that matches your agent:

### Option A: Unified `gemini-skills` CLI (Antigravity, Claude Code & Codex)

Works on **macOS, Linux, and Windows** (Python 3.10+, zero external dependencies):

```bash
git clone https://github.com/yogacheung/gemini-skills.git ~/gemini-skills
cd ~/gemini-skills && pip install -e .   # or: pipx install -e . / uv tool install -e .

# Install all 43 skills as one toggleable Global Antigravity Plugin
gemini-skills install --all --target antigravity-plugin

# Or install a focused profile into your current project (.agents/skills/)
gemini-skills install --profile core --workspace /path/to/your-project

# Or target Claude Code (~/.claude/skills/) or Codex (~/.agents/skills/)
gemini-skills install --profile fullstack --target claude --global
gemini-skills install --profile writing --target codex --global
```

*(No `pip install`? Run `python3 -m gemini_skills_cli.manager ...` directly from the cloned directory.)*

### Option B: Claude Code Native Marketplace

```bash
/plugin marketplace add yogacheung/gemini-skills

# Install one bundle or the full suite (gemini-skills@gemini-skills)
/plugin install gemini-skills-core@gemini-skills
/plugin install gemini-skills-fullstack@gemini-skills
```

### Option C: Cross-Agent `npx skills` CLI

```bash
npx skills add yogacheung/gemini-skills -a antigravity
npx skills add yogacheung/gemini-skills -a claude-code   # add -g for global
npx skills add yogacheung/gemini-skills -a codex
```

<details>
<summary><strong>Option D: Manual Copy / Symlink (macOS, Linux & Windows)</strong></summary>

**macOS / Linux — Global Antigravity Plugin (single toggle in Customizations):**
```bash
git clone https://github.com/yogacheung/gemini-skills.git /tmp/gemini-skills
mkdir -p ~/.gemini/config/plugins/gemini-skills/skills
cp /tmp/gemini-skills/plugin.json ~/.gemini/config/plugins/gemini-skills/plugin.json
cp -R /tmp/gemini-skills/.agents/skills/. ~/.gemini/config/plugins/gemini-skills/skills/
```

**macOS / Linux — Project-local selective copy:**
```bash
mkdir -p .agents/skills
cp -R /tmp/gemini-skills/.agents/skills/gemini-strict-exec .agents/skills/
cp -R /tmp/gemini-skills/.agents/skills/skill-vetter .agents/skills/
```

**Windows (PowerShell) — Global Antigravity Plugin:**
```powershell
git clone https://github.com/yogacheung/gemini-skills.git "$env:TEMP\gemini-skills"
New-Item -ItemType Directory -Force -Path "$HOME\.gemini\config\plugins\gemini-skills\skills" | Out-Null
Copy-Item -Force "$env:TEMP\gemini-skills\plugin.json" "$HOME\.gemini\config\plugins\gemini-skills\plugin.json"
Copy-Item -Recurse -Force "$env:TEMP\gemini-skills\.agents\skills\*" "$HOME\.gemini\config\plugins\gemini-skills\skills\"
```

</details>

> Inside an active Antigravity CLI session? Run `/skills reload` after installing. On Windows, use `python` or `py -3` if running scripts directly.

---

## Curated Profiles

Install only the bundle you need to keep your customization budget minimal:

| Profile | Skills | Est. Budget | Claude Marketplace Bundle | Best For |
| :--- | :---: | :---: | :--- | :--- |
| `core` | 13 | ~1,535 tokens | `gemini-skills-core@gemini-skills` | `grill-me`, project kickoff, digital workforce, strict coding, debugging, `codebase-graphify`, eval harnesses, handoffs, quota fallback, skill discovery/authoring/vetting |
| `fullstack` | 12 | ~1,425 tokens | `gemini-skills-fullstack@gemini-skills` | Next.js, bespoke UI craft, backend APIs, Postgres/RLS, reverse-API compiler, AppSec/malware scanning, MCP, CI, worktrees, WCAG, Playwright, GCP/ADK |
| `gamedev` | 5 | ~631 tokens | `gemini-skills-gamedev@gemini-skills` | Game Design Bible (level/visuals/feel craft), cross-platform engines, HTML5 web game loop & playtest, arena shooters, Agent Sprite Forge & 2D sprite animation |
| `writing` | 5 | ~566 tokens | `gemini-skills-writing@gemini-skills` | Unified prose humanizer/technical de-AI/house-style scrubber, citation checks, collaborative specs, interactive study visuals (Mind Map/Flash Cards/Cheat Sheet), PDF/XLSX/SVG |
| `video` | 9 | ~1,131 tokens | `gemini-skills-video@gemini-skills` | FFmpeg editing, SRT/VTT cut planning, NVIDIA `nano-code2video`, comic-to-anime, YouTube montages, 9:16 Reels, `iso-mechanica` + Exploded View, Remotion, Manim |
| `all` | 44 | ~5,232 tokens | `gemini-skills@gemini-skills` | Complete suite as a single plugin |

---

## Skill Catalog

### Core: Reliability, Debugging & Skill Tooling (`core`)

| Skill | Summary | Trigger / CLI |
| :--- | :--- | :--- |
| [`grill-me`](./.agents/skills/grill-me/SKILL.md) | Stateless design-tree interview with numbered `❓` / `➡️` frontier rounds, facts-vs-decisions split, prototyping escape hatch, and shared-understanding gate. | `/grill-me` |
| [`project-kickoff-orchestrator`](./.agents/skills/project-kickoff-orchestrator/SKILL.md) | 9-step project lifecycle: lean skill-switching worker pool, guided requirements (`grill-me`), phase/resource allocation, test-gated execution, ticketing, QA, and HTML report. | `/project-kickoff-orchestrator` · `project-tracker` |
| [`digital-employee-workforce`](./.agents/skills/digital-employee-workforce/SKILL.md) | Designs and operates a multi-agent Digital Employee Workforce: company/ops intake, missing-info prompts, headcount sizing, interactive HTML Command Center, and task-to-position-skill graduation. | `/digital-employee-workforce` · `workforce-ops` |
| [`gemini-strict-exec`](./.agents/skills/gemini-strict-exec/SKILL.md) | Inspect-before-edit, minimal surgical diffs, failing-test-first bug fixes, and verified command output before reporting "done". | `/gemini-strict-exec` |
| [`systematic-debugging`](./.agents/skills/systematic-debugging/SKILL.md) | Root-cause-first debugging via minimal repro scripts, input/state isolation, `git bisect`, and regression tests. | `/systematic-debugging` |
| [`codebase-graphify`](./.agents/skills/codebase-graphify/SKILL.md) | Zero-LLM local structural knowledge graph (`graph.json`, `GRAPH_REPORT.md`) with `query`/`path`/`impact` lookups to cut navigation tokens on repos `>= 15` files. | `/codebase-graphify` |
| [`eval-harness-forge`](./.agents/skills/eval-harness-forge/SKILL.md) | Builds local JSONL evaluation harnesses for prompts, agents, and RAG pipelines with deterministic assertions and baseline-vs-candidate regression gating. | `/eval-harness-forge` |
| [`agent-handoff`](./.agents/skills/agent-handoff/SKILL.md) | Compresses session state into a portable `HANDOFF.md` (Antigravity ↔ Claude ↔ Codex) while filtering noisy terminal logs. | `/agent-handoff` |
| [`local-ai-quota-fallback`](./.agents/skills/local-ai-quota-fallback/SKILL.md) | Project-agnostic operational fallback to local Ollama/diffusion models inside isolated branches when cloud APIs hit HTTP 429/503 limits or offline mode is required. | `/local-ai-quota-fallback` |
| [`skill-budget-auditor`](./.agents/skills/skill-budget-auditor/SKILL.md) | Validates frontmatter, negative triggers, line/byte ceilings, symlinks, and 20K customization-budget usage. | `/skill-budget-auditor` · `skill-budget-auditor` |
| [`skill-vetter`](./.agents/skills/skill-vetter/SKILL.md) | Layered security vetting: dotfiles, escaping symlinks, unsafe patterns, NVIDIA SkillSpector, and optional local Ollama review. | `/skill-vetter` · `skill-vetter` |
| [`skill-finder`](./.agents/skills/skill-finder/SKILL.md) | Searches local/installed skills and external registries to find useful, task-relevant, spec-compliant, and security-vetted skills while filtering out unsafe or mismatched candidates. | `/skill-finder` · `skill-finder` |
| [`skill-author`](./.agents/skills/skill-author/SKILL.md) | Guides creating new `agentskills.io`-compliant skills with templates and mandatory post-build audit/vet gates. | `/skill-author` |

### Full-Stack, AppSec, CI & Google Cloud (`fullstack`)

| Skill | Summary | Trigger / CLI |
| :--- | :--- | :--- |
| [`enterprise-frontend-architect`](./.agents/skills/enterprise-frontend-architect/SKILL.md) | Next.js App Router & TypeScript architecture: `DESIGN.md` tokens, auth-guarded layouts, SSR/ISR caching, and CSP headers. | `/enterprise-frontend-architect` · `frontend-arch-check` |
| [`enterprise-backend-api`](./.agents/skills/enterprise-backend-api/SKILL.md) | Production FastAPI / Node.js / Go APIs: OAuth2/JWT + RBAC, rate limiting, idempotency, OpenTelemetry, `/healthz` + `/readyz`, non-root Dockerfiles. | `/enterprise-backend-api` · `api-readiness-check` |
| [`enterprise-db-architect`](./.agents/skills/enterprise-db-architect/SKILL.md) | PostgreSQL / Prisma / Alembic schemas: multi-tenant RLS, expand-and-contract migrations, connection pooling, `EXPLAIN ANALYZE` tuning. | `/enterprise-db-architect` · `migration-lint` |
| [`reverse-api-forge`](./.agents/skills/reverse-api-forge/SKILL.md) | Compiles browser HAR captures into redacted OpenAPI 3.1 specs and typed clients/FastMCP tools with deterministic safe scanning. | `/reverse-api-forge` |
| [`code-security-reviewer`](./.agents/skills/code-security-reviewer/SKILL.md) | Differential `git diff` OWASP reviews, static source scans (credentials, SQL interpolation, dynamic eval, TLS), and local CVE checks. | `/code-security-reviewer` · `code-security-reviewer` |
| [`mcp-server-builder`](./.agents/skills/mcp-server-builder/SKILL.md) | Python (`FastMCP`) & TypeScript MCP server scaffolding with least-privilege tool schemas, pinned runners, and manifest validation. | `/mcp-server-builder` · `mcp-manifest-check` |
| [`gh-ci-pr-loop`](./.agents/skills/gh-ci-pr-loop/SKILL.md) | Triages failing GitHub Actions runs (`gh run view --log-failed`), reproduces locally, and resolves PR review threads. | `/gh-ci-pr-loop` |
| [`git-worktree-flow`](./.agents/skills/git-worktree-flow/SKILL.md) | Isolated `git worktree` branches, clean test-baseline checks, atomic conventional commits, and non-destructive cleanup. | `/git-worktree-flow` |
| [`craft-web-design`](./.agents/skills/craft-web-design/SKILL.md) | Guides bespoke web UI/UX design with intentional typography pairings, editorial/grid layouts, and deterministic slop-tell scanning. | `/craft-web-design` |
| [`ui-accessibility-audit`](./.agents/skills/ui-accessibility-audit/SKILL.md) | Audits HTML/JSX/TSX/CSS/React/Next.js for WCAG 2.1 AA accessibility and performance anti-patterns in terse `file:line` format. | `/ui-accessibility-audit` |
| [`playwright-local-verify`](./.agents/skills/playwright-local-verify/SKILL.md) | Headless Chromium verification on local servers across desktop (`1440x900`) and mobile (`375x812`) viewports with screenshots. | `/playwright-local-verify` · `playwright-verify` |
| [`google-cloud-adk-ops`](./.agents/skills/google-cloud-adk-ops/SKILL.md) | Google ADK agent scaffolding, Gemini Context Caching / Batch API, Cloud Run / Firebase pre-deploy checks, and Ollama fallback routing. | `/google-cloud-adk-ops` |

### Game Development & Sprite Craft (`gamedev`)

| Skill | Summary | Trigger / CLI |
| :--- | :--- | :--- |
| [`game-design-studio`](./.agents/skills/game-design-studio/SKILL.md) | End-to-end game design & production (level metrics/soft-lock checks, 3-tier game visuals, game feel/juice, roadmap) with a zero-CDN interactive HTML Bible & Tracker. | `/game-design-studio` · `game-studio` |
| [`cross-platform-game-stack`](./.agents/skills/cross-platform-game-stack/SKILL.md) | Recommends and scaffolds game engines/architectures across Web, Mobile, Windows, macOS, and Python (Godot, Unity, Unreal, Phaser, Pygame-CE, Flame). | `/cross-platform-game-stack` · `recommend-game-stack` |
| [`web-game-workflow`](./.agents/skills/web-game-workflow/SKILL.md) | Standardizes HTML5 web game loop, game feel/visuals, input hygiene, automated playtesting, and Playwright desktop/mobile QA. | `/web-game-workflow` |
| [`arena-shooter-craft`](./.agents/skills/arena-shooter-craft/SKILL.md) | Top-down 2D arena shooter combat systems: twin-stick/touch controls, dash i-frames, wave/boss AI, Special Skill charge loops, and layered Canvas VFX/SFX. | `/arena-shooter-craft` |
| [`desktop-sprite-animator`](./.agents/skills/desktop-sprite-animator/SKILL.md) | Reference-grounded 2D sprite & overlay animation with Agent Sprite Forge CLI (`sprite_forge.py` -> Godot/Phaser/Tiled), chroma-key matting, measured anchors, and contact-sheet QA. | `/desktop-sprite-animator` |

### Writing, Style & Local Documents (`writing`)

| Skill | Summary | Trigger / CLI |
| :--- | :--- | :--- |
| [`prose-humanizer-scrubber`](./.agents/skills/prose-humanizer-scrubber/SKILL.md) | Unified 3-mode scrubber: general prose humanizer, technical/academic de-AI (preserving metrics/citations/code), and house-style team voice (commits, PRs, releases). | `/prose-humanizer-scrubber` · `scrub-ai-footprints` |
| [`doc-coauthoring-flow`](./.agents/skills/doc-coauthoring-flow/SKILL.md) | 3-stage collaborative drafting (`grill-me` context lock → section-by-section diff edits → fresh-reader test) with plain-language precision mode. | `/doc-coauthoring-flow` |
| [`citation-integrity-checker`](./.agents/skills/citation-integrity-checker/SKILL.md) | Verifies LaTeX, BibTeX, and Markdown citations for undefined keys, unused entries, placeholder URLs/DOIs, and malformed arXiv IDs. | `/citation-integrity-checker` · `citation-check` |
| [`study-visual-forge`](./.agents/skills/study-visual-forge/SKILL.md) | Compiles any topic, codebase, or lesson into interactive offline Mind Maps (SVG), 3D Flash Cards (with Anki CSV), and printable Cheat Sheets from one bilingual JSON study pack. | `/study-visual-forge` |
| [`local-doc-forge`](./.agents/skills/local-doc-forge/SKILL.md) | Deterministic local PDF, DOCX, XLSX, PPTX, and SVG generation and PDF inspection without cloud sandbox assumptions. | `/local-doc-forge` · `doc-forge` |

### Video, Motion Graphics & Explainers (`video`)

| Skill | Summary | Trigger / CLI |
| :--- | :--- | :--- |
| [`ffmpeg-video-editor`](./.agents/skills/ffmpeg-video-editor/SKILL.md) | Local FFmpeg & `ffprobe` editing: lossless trim/concat, `silencedetect`, `loudnorm`, `9:16` Shorts/Reels reframing, and dry-run planning. | `/ffmpeg-video-editor` · `media-probe` |
| [`video-transcript-cuts`](./.agents/skills/video-transcript-cuts/SKILL.md) | Transcript-driven edits from Whisper/Gemini `SRT`/`VTT` captions, dead-air/retake cut lists, interactive zero-CDN HTML storyboards, and subtitle burn-in. | `/video-transcript-cuts` · `srt-cut-planner` · `video-storyboard` |
| [`remotion-video-studio`](./.agents/skills/remotion-video-studio/SKILL.md) | Frame-driven React/TypeScript motion-graphics videos (`Composition`, `Sequence`, `spring`/`interpolate`), Studio preview, and MP4/WebM/GIF renders. | `/remotion-video-studio` |
| [`manim-explainer`](./.agents/skills/manim-explainer/SKILL.md) | Python mathematical and technical explainer animations (`Scene`, `MathTex`, `Transform`), visual hierarchy & real SVG/data inputs, narration alignment, `SRT` muxing, and isolated outputs. | `/manim-explainer` |
| [`nano-code2video`](./.agents/skills/nano-code2video/SKILL.md) | Produces editable code-driven 3D/2D videos across Blender (`bpy`), Three.js/WebGL, Python 2D, and GLSL using Planner-Coder-Critic discipline and FFmpeg contact-sheet QA. | `/nano-code2video` |
| [`comic-to-anime-video`](./.agents/skills/comic-to-anime-video/SKILL.md) | Converts ordered comic, manga, or illustrated-page batches and PDFs into animated story videos via a local 5-stage pipeline (ingestion, two-pass VLM storyboarding, face-safe redraw, I2V motion, chunked FFmpeg assembly). | `/comic-to-anime-video` |
| [`social-reel-engine`](./.agents/skills/social-reel-engine/SKILL.md) | Produces 9:16 vertical short-form videos with A/B hooks, bilingual EN/ZH SRT subtitles, FFmpeg/Remotion render plans, and interactive HTML Studio preview. | `/social-reel-engine` |
| [`iso-mechanica`](./.agents/skills/iso-mechanica/SKILL.md) | Interactive isometric SVG machine explainers with 4-tone shading, live simulation controls, bilingual EN/ZH overlays, and deterministic 3D geometry auditing. | `/iso-mechanica` |
| [`youtube-event-montage`](./.agents/skills/youtube-event-montage/SKILL.md) | Produces 16:9 1080p YouTube highlight reels from event photos, video clips, and music with contact-sheet inspection, creative planning, and post-render verification. | `/youtube-event-montage` · `montage-inspect` · `montage-build` |

---

## Examples & Live Demos

Run the built-in demo suite to test all **25 skills** end-to-end against realistic sample fixtures (takes ~1 second, zero external dependencies, writes only to `/tmp`):

```bash
python3 examples/run_demos.py                 # Test all 25 skills
python3 examples/run_demos.py --profile core  # Test a single profile (core|fullstack|writing|video)
```

Browse the full **Prompt → Fixture → Expected Output** cookbook in [`examples/README.md`](./examples/README.md).

### Sample Prompts

- **Fix a bug without scope creep**: `Use /gemini-strict-exec to reproduce and fix examples/fixtures/debugging-sample/buggy_clamp.py`
- **Hand off a long session**: `Run /agent-handoff so I can resume this auth refactor in a fresh session`
- **Audit frontend & database before PR**: `Run /ui-accessibility-audit on examples/fixtures/frontend-sample/src/app/SampleCard.tsx and /enterprise-db-architect on examples/fixtures/migrations-sample`
- **Humanize a draft & scrub invisible Unicode**: `Run /prose-humanizer-scrubber on examples/fixtures/writing-sample/ai_draft.md`
- **Plan cuts from captions**: `Use /video-transcript-cuts to trim silent gaps > 1.5s from examples/fixtures/video-sample/demo.srt`

---

## CLI Commands

Installing the package once (`pip install -e .` or `pipx install -e .`) exposes 13 short commands globally across macOS, Linux, and Windows:

| Command | What It Runs |
| :--- | :--- |
| `gemini-skills` | Skill & plugin manager (`profiles`, `list`, `install`, `uninstall`, `status`) |
| `skill-finder` | Task-relevant, safe, and spec-compliant skill finder & ranker |
| `skill-budget-auditor` | Frontmatter, negative-trigger, symlink & 20K budget auditor |
| `skill-vetter` | Static, filesystem, SkillSpector & optional Ollama security scanner |
| `code-security-reviewer` | Application source security & hardcoded-credential scanner |
| `mcp-manifest-check` | MCP server config & tool JSON schema validator |
| `frontend-arch-check` | Next.js/React CSP header, boundary & `NEXT_PUBLIC_` leak checker |
| `api-readiness-check` | Backend `/healthz`/`/readyz`, CORS & root-Dockerfile auditor |
| `migration-lint` | SQL/Prisma/Alembic destructive-lock & rollback linter |
| `scrub-ai-footprints` | Invisible zero-width Unicode, NBSP, em-dash & cliché scrubber |
| `media-probe` | `ffprobe` media inspector & dry-run trim/reframe command planner |
| `srt-cut-planner` | `.srt`/`.vtt` silent-gap, retake & filler detector + FFmpeg cut-list planner |
| `video-storyboard` | Zero-CDN interactive HTML video storyboard with timeline, Keep/Cut toggles, notes & EDL/FFmpeg export |
| `playwright-verify` | Headless Chromium desktop/mobile page & console-error verifier |
| `doc-forge` | Local PDF, DOCX, XLSX, PPTX & SVG report generator |
| `citation-check` | LaTeX, BibTeX & Markdown citation integrity checker |
| `project-tracker` | Phased project plan, test-gated task & issue ticket CLI |
| `project-report` | Interactive zero-CDN HTML project report with feedback export |
| `game-studio` | Game Design Bible JSON tracker & zero-CDN interactive HTML dashboard |
| `recommend-game-stack` | Deterministic game engine & framework recommender across Web/Mobile/Desktop/Python |
| `montage-inspect` | Event photo/video visual contact-sheet & metadata curator |
| `montage-build` | 16:9 1080p YouTube event montage renderer from storyboard JSON |
| `workforce-ops` | Digital Employee Workforce intake, headcount sizer, task-learning skill exporter & HTML Command Center |

---

## Security & Verification

Run the full budget and security suite locally at any time:

```bash
# With CLI installed
skill-budget-auditor
skill-vetter --with-ollama

# Or directly with python3
python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/
python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/ --recursive
```

---

## Repository Structure

```text
gemini-skills/
├── README.md
├── plugin.json                 # Antigravity plugin manifest (43-skill bundle)
├── .claude-plugin/             # Claude Code plugin & modular marketplace manifests
├── pyproject.toml              # Cross-platform CLI entry points
├── gemini_skills_cli/          # Unified manager CLI & script launcher
├── examples/                   # Runnable demo suite (run_demos.py), cookbook & sample fixtures
└── .agents/
    └── skills/
        └── <skill-name>/
            ├── SKILL.md        # Frontmatter metadata + concise workflow
            ├── scripts/        # Optional deterministic Python/Bash helpers (--help)
            ├── references/     # Optional deep-dive docs loaded on demand
            └── resources/      # Optional templates and checklists
```
