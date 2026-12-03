# Gemini Skills

A curated, security-vetted collection of **25 [Agent Skills](https://agentskills.io/home)** built specifically for **Google Antigravity** (App, CLI, and IDE) and **Gemini** coding workflows—while remaining portable across any [`agentskills.io`](https://agentskills.io/specification)-compatible agent (including Claude Code and OpenAI Codex).

## Why This Pack?

Most community skill repositories are raw ports of Claude prompts that ignore Antigravity's runtime constraints and Gemini's execution habits. Every skill in this repository is designed to:

- **Stay lightweight**: All 25 skills combined use only **~2,709 tokens (~13.5%)** of Antigravity's 20,000-token customization budget, with concise `SKILL.md` files under 500 lines and 24 KB.
- **Trigger accurately**: Every skill includes explicit `"Don't use for..."` negative triggers to prevent accidental activation.
- **Offload deterministic work to scripts**: Parsing, auditing, headless browser checks, and document generation run via local `--help`-documented Python/Bash scripts rather than burning context tokens.
- **Pass layered security checks**: Every skill is audited for hidden dotfiles, escaping symlinks, unsafe shell/credential patterns, and static/YARA rules before release.

---

## Available Skills

### Workflow, Reliability & Security

| Skill | What It Does | Invoke / Trigger |
| :--- | :--- | :--- |
| [`gemini-strict-exec`](./.agents/skills/gemini-strict-exec/SKILL.md) | Enforces inspect-before-edit, minimal surgical diffs, failing-test-first bug fixes, and verified command output before claiming "done". | Auto-triggers on bug fixes/refactors or `/gemini-strict-exec` |
| [`agent-handoff`](./.agents/skills/agent-handoff/SKILL.md) | Compresses active session state into a portable `HANDOFF.md` (Antigravity ↔ Claude Code ↔ Codex) while filtering noisy terminal logs. | `/agent-handoff` |
| [`skill-budget-auditor`](./.agents/skills/skill-budget-auditor/SKILL.md) | Validates YAML frontmatter, negative triggers, line/byte ceilings, symlink depth, and 20K customization-budget usage. | `/skill-budget-auditor` or `scripts/audit_skills.py` |
| [`skill-vetter`](./.agents/skills/skill-vetter/SKILL.md) | Security-vets skills before install or push: checks dotfiles, symlinks, unsafe shell/credential patterns, [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector), and optional local Ollama review. | `/skill-vetter` or `scripts/vet_skill.py` |

### Developer Velocity & Quality Gates

| Skill | What It Does | Invoke / Trigger |
| :--- | :--- | :--- |
| [`gh-ci-pr-loop`](./.agents/skills/gh-ci-pr-loop/SKILL.md) | Triages failing GitHub Actions runs (`gh run view --log-failed`), reproduces locally, and resolves PR review threads. | `/gh-ci-pr-loop` |
| [`ui-accessibility-audit`](./.agents/skills/ui-accessibility-audit/SKILL.md) | Audits HTML/JSX/TSX/CSS/React/Next.js for WCAG 2.1 AA accessibility and performance anti-patterns in terse `file:line` format. | `/ui-accessibility-audit` |
| [`playwright-local-verify`](./.agents/skills/playwright-local-verify/SKILL.md) | Runs headless Chromium checks on local servers across desktop (`1440x900`) and mobile (`375x812`) viewports, capturing console errors and screenshots. | `/playwright-local-verify` |

### Writing, Documents & Google Cloud

| Skill | What It Does | Invoke / Trigger |
| :--- | :--- | :--- |
| [`de-ai-technical-writer`](./.agents/skills/de-ai-technical-writer/SKILL.md) | Strips AI-writing tells from READMEs, RFCs, and papers while keeping metrics, citations, URLs, and code blocks intact. | `/de-ai-technical-writer` |
| [`prose-humanizer-scrubber`](./.agents/skills/prose-humanizer-scrubber/SKILL.md) | Runs a 2-pass Wikipedia *Signs of AI writing* rewrite plus deterministic invisible-Unicode/em-dash/cliché scrubbing while preserving code blocks, math, and URLs. | `/prose-humanizer-scrubber` or `scripts/scrub_ai_footprints.py` |
| [`doc-coauthoring-flow`](./.agents/skills/doc-coauthoring-flow/SKILL.md) | Guides 3-stage collaborative drafting (context lock → section-by-section diff edits → fresh-reader test) with precision-preserving plain-language mode. | `/doc-coauthoring-flow` |
| [`house-style-voice`](./.agents/skills/house-style-voice/SKILL.md) | Enforces custom team voice rules, banned-word lists, and concise human-teammate tone across docs, announcements, commit messages, and PR reviews. | `/house-style-voice` |
| [`local-doc-forge`](./.agents/skills/local-doc-forge/SKILL.md) | Generates and inspects local PDF, DOCX, XLSX, PPTX, and SVG files via deterministic Python scripts. | `/local-doc-forge` |
| [`google-cloud-adk-ops`](./.agents/skills/google-cloud-adk-ops/SKILL.md) | Guides Google ADK agent scaffolding, Gemini Context Caching / Batch API, Cloud Run / Firebase pre-deploy checks, and local Ollama fallback routing. | `/google-cloud-adk-ops` |

### Enterprise Full-Stack (Website, Server & Database)

| Skill | What It Does | Invoke / Trigger |
| :--- | :--- | :--- |
| [`enterprise-frontend-architect`](./.agents/skills/enterprise-frontend-architect/SKILL.md) | Architects Next.js App Router / TypeScript apps with `DESIGN.md` token systems, auth-guarded layouts, SSR/ISR caching boundaries, CSP headers, and automated architecture checks. | `/enterprise-frontend-architect` or `scripts/check_frontend_arch.py` |
| [`enterprise-backend-api`](./.agents/skills/enterprise-backend-api/SKILL.md) | Designs and hardens FastAPI / Node.js / Go APIs with OAuth2/JWT + RBAC, rate limiting, idempotency keys, OpenTelemetry logs, `/healthz` + `/readyz` probes, and non-root Dockerfiles. | `/enterprise-backend-api` or `scripts/check_api_readiness.py` |
| [`enterprise-db-architect`](./.agents/skills/enterprise-db-architect/SKILL.md) | Architects PostgreSQL / Prisma / Alembic schemas with multi-tenant RLS, zero-downtime expand-and-contract migrations, connection pooling, `EXPLAIN ANALYZE` tuning, and migration linting. | `/enterprise-db-architect` or `scripts/lint_migrations.py` |

### Debugging, AppSec, MCP & Meta-Tooling

| Skill | What It Does | Invoke / Trigger |
| :--- | :--- | :--- |
| [`systematic-debugging`](./.agents/skills/systematic-debugging/SKILL.md) | Enforces root-cause-first debugging via minimal repro scripts, input/state isolation, `git bisect`, falsifiable hypotheses, and automated regression tests. | `/systematic-debugging` |
| [`code-security-reviewer`](./.agents/skills/code-security-reviewer/SKILL.md) | Runs differential `git diff` OWASP reviews, static source scans (credentials, SQL interpolation, dynamic eval, shell mode, TLS), and local CVE checks (`pip-audit`/`npm audit`/`osv-scanner`). | `/code-security-reviewer` or `scripts/scan_repo_security.py` |
| [`mcp-server-builder`](./.agents/skills/mcp-server-builder/SKILL.md) | Scaffolds Python (`FastMCP`) and TypeScript MCP servers with least-privilege tool schemas, pinned runners, and automated manifest validation. | `/mcp-server-builder` or `scripts/validate_mcp_manifest.py` |
| [`git-worktree-flow`](./.agents/skills/git-worktree-flow/SKILL.md) | Manages isolated `git worktree` branches with clean test-baseline checks, atomic conventional commits, and safe non-destructive cleanup. | `/git-worktree-flow` |
| [`skill-author`](./.agents/skills/skill-author/SKILL.md) | Guides authoring new `agentskills.io`-compliant Antigravity skills with negative triggers, `--help` scripts, and mandatory `audit_skills.py` + `vet_skill.py` checks. | `/skill-author` |

### Video, Motion Graphics & Explainers

| Skill | What It Does | Invoke / Trigger |
| :--- | :--- | :--- |
| [`ffmpeg-video-editor`](./.agents/skills/ffmpeg-video-editor/SKILL.md) | Edits local video/audio with FFmpeg & `ffprobe` (lossless trim/concat, `silencedetect`, `loudnorm`, `9:16` Shorts/Reels reframing) backed by a dry-run planner/probe script. | `/ffmpeg-video-editor` or `scripts/media_probe.py` |
| [`video-transcript-cuts`](./.agents/skills/video-transcript-cuts/SKILL.md) | Plans transcript-driven edits from Whisper/Gemini `SRT`/`VTT` captions, keyframe contact sheets, dead-air/retake cut lists, and subtitle burn-in. | `/video-transcript-cuts` or `scripts/srt_cut_planner.py` |
| [`remotion-video-studio`](./.agents/skills/remotion-video-studio/SKILL.md) | Builds frame-driven React/TypeScript motion-graphics videos with Remotion (`Composition`, `Sequence`, `spring`/`interpolate`), Studio preview, and gated MP4/WebM/GIF renders. | `/remotion-video-studio` |
| [`manim-explainer`](./.agents/skills/manim-explainer/SKILL.md) | Creates Python mathematical and technical explainer animations with Manim (`Scene`, `MathTex`, `Transform`), narration timing alignment, `SRT` muxing, and isolated render output. | `/manim-explainer` |

---

## Installation

Install **only the skills you need** to keep your agent's customization budget lean (~20,000 tokens shared across active skills).

### macOS

**Project-local (recommended):**

```bash
git clone https://github.com/yogacheung/gemini-skills.git /tmp/gemini-skills

mkdir -p .agents/skills
cp -R /tmp/gemini-skills/.agents/skills/gemini-strict-exec .agents/skills/
cp -R /tmp/gemini-skills/.agents/skills/skill-vetter .agents/skills/
```

**Global (all workspaces):**

```bash
git clone https://github.com/yogacheung/gemini-skills.git ~/gemini-skills
mkdir -p ~/.gemini/config/skills

# Point the symlink directly to the folder containing SKILL.md
ln -s ~/gemini-skills/.agents/skills/gemini-strict-exec ~/.gemini/config/skills/gemini-strict-exec
```

### Linux

**Project-local (recommended):**

```bash
git clone https://github.com/yogacheung/gemini-skills.git /tmp/gemini-skills

mkdir -p .agents/skills
cp -r /tmp/gemini-skills/.agents/skills/gemini-strict-exec .agents/skills/
cp -r /tmp/gemini-skills/.agents/skills/skill-vetter .agents/skills/
```

**Global (all workspaces):**

```bash
git clone https://github.com/yogacheung/gemini-skills.git ~/gemini-skills
mkdir -p ~/.gemini/config/skills

# Point the symlink directly to the folder containing SKILL.md
ln -s ~/gemini-skills/.agents/skills/gemini-strict-exec ~/.gemini/config/skills/gemini-strict-exec
```

### Windows (PowerShell)

**Project-local (recommended):**

```powershell
git clone https://github.com/yogacheung/gemini-skills.git "$env:TEMP\gemini-skills"

New-Item -ItemType Directory -Force -Path ".agents\skills" | Out-Null
Copy-Item -Recurse -Force "$env:TEMP\gemini-skills\.agents\skills\gemini-strict-exec" ".agents\skills\"
Copy-Item -Recurse -Force "$env:TEMP\gemini-skills\.agents\skills\skill-vetter" ".agents\skills\"
```

**Global (all workspaces):**

```powershell
git clone https://github.com/yogacheung/gemini-skills.git "$HOME\gemini-skills"
New-Item -ItemType Directory -Force -Path "$HOME\.gemini\config\skills" | Out-Null

# Copy (works without Developer Mode or Admin privileges)
Copy-Item -Recurse -Force "$HOME\gemini-skills\.agents\skills\gemini-strict-exec" "$HOME\.gemini\config\skills\"

# Optional symlink (requires Windows Developer Mode or an elevated PowerShell)
# New-Item -ItemType SymbolicLink -Path "$HOME\.gemini\config\skills\gemini-strict-exec" -Target "$HOME\gemini-skills\.agents\skills\gemini-strict-exec"
```

### Global Antigravity Plugin Bundle (All 25 Skills, Single Toggle)

Install the full suite as a single Antigravity plugin under `~/.gemini/config/plugins/gemini-skills/` so you can enable or disable all 25 skills together from the Antigravity Customizations page (loads automatically on the next turn; ~13.5% of the 20K customization budget):

**macOS / Linux:**

```bash
git clone https://github.com/yogacheung/gemini-skills.git /tmp/gemini-skills

mkdir -p ~/.gemini/config/plugins/gemini-skills/skills
cp /tmp/gemini-skills/plugin.json ~/.gemini/config/plugins/gemini-skills/plugin.json
cp -R /tmp/gemini-skills/.agents/skills/. ~/.gemini/config/plugins/gemini-skills/skills/
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/yogacheung/gemini-skills.git "$env:TEMP\gemini-skills"

New-Item -ItemType Directory -Force -Path "$HOME\.gemini\config\plugins\gemini-skills\skills" | Out-Null
Copy-Item -Force "$env:TEMP\gemini-skills\plugin.json" "$HOME\.gemini\config\plugins\gemini-skills\plugin.json"
Copy-Item -Recurse -Force "$env:TEMP\gemini-skills\.agents\skills\*" "$HOME\.gemini\config\plugins\gemini-skills\skills\"
```

To update later, re-pull the repo and re-copy `plugin.json` and `.agents/skills/`. If you are inside an Antigravity CLI session after adding skills, run `/skills reload` to refresh slash commands. *(On Windows, use `python` or `py -3` instead of `python3` when running helper scripts in `scripts/`.)*

---

## Usage Examples

- **Prevent scope creep & unverified fixes**:
  > `Use /gemini-strict-exec to fix the pagination bug in src/api.py`
- **Hand off a long session cleanly**:
  > `Run /agent-handoff so I can continue this auth refactor in a fresh session`
- **Audit a React component before PR**:
  > `Run /ui-accessibility-audit on src/components/PricingTable.tsx`
- **Verify a local dev server visually**:
  > `Start the dev server and run /playwright-local-verify on http://localhost:3000`
- **Vet a third-party skill before installing it**:
  > `Run /skill-vetter on ./downloaded-skill`

---

## Short CLI Commands (macOS, Linux & Windows)

Instead of typing long script paths like `python3 .agents/skills/skill-vetter/scripts/vet_skill.py`, install the lightweight CLI entry points once from the repo root:

```bash
# Using pip (macOS / Linux / Windows)
pip install -e .

# Or install globally as isolated CLI tools (recommended)
pipx install -e .
# or: uv tool install -e .
```

Once installed, run any helper directly from anywhere:

| Short Command | Underlying Skill Script |
| :--- | :--- |
| `skill-vetter` | Security & malware scan (defaults to `.agents/skills/ --recursive`) |
| `skill-budget-auditor` | Frontmatter, negative-trigger & 20K budget check (defaults to `.agents/skills/`) |
| `code-security-reviewer` | Static source security & credential scanner |
| `mcp-manifest-check` | MCP server manifest & schema validator |
| `frontend-arch-check` | Next.js/React security header & env-leak check |
| `api-readiness-check` | Backend health probe, CORS & Dockerfile audit |
| `migration-lint` | SQL/Prisma/Alembic lock & migration linter |
| `scrub-ai-footprints` | Invisible Unicode & AI-cliché scrubber |
| `media-probe` | FFprobe media inspector & trim/reframe planner |
| `srt-cut-planner` | SRT/VTT silent-gap & cut-list planner |
| `playwright-verify` | Headless Chromium desktop/mobile page check |
| `doc-forge` | Local PDF/DOCX/XLSX/PPTX/SVG report builder |

---

## Verify & Security-Check Locally

Run the bundled budget and security scanners across the entire repository at any time:

```bash
# With short CLI commands installed:
skill-budget-auditor
skill-vetter --with-ollama

# Or directly without installing:
python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/
python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/ --recursive
```

---

## Repository Structure

```text
gemini-skills/
├── README.md
├── plugin.json               # Antigravity plugin manifest (25 skills bundle)
├── pyproject.toml
├── .gitignore
├── gemini_skills_cli/        # Cross-platform short CLI launcher
└── .agents/
    └── skills/
        └── <skill-name>/
            ├── SKILL.md      # Trigger metadata + concise instructions
            ├── scripts/      # Optional deterministic Python/Bash helpers
            ├── references/   # Optional deep-dive docs loaded on demand
            └── resources/    # Optional templates and checklists
```
