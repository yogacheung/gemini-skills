# Antigravity Build Tasks: Gemini Skills Suite

Use this task plan to instruct **Google Antigravity** to build, test, security-vet, and prepare all 10 skills in this repository before pushing to Git.

---

## Global Rules for Antigravity During Execution

1. **Standard Compliance**: Every skill must live under `.agents/skills/<skill-name>/` and conform to the [Agent Skills specification](https://agentskills.io/specification) and [Antigravity Skills Docs](https://antigravity.google/docs/skills/).
2. **Budget Limits**:
   - `SKILL.md` `name`: lowercase alphanumeric + hyphens, `<= 64` chars, matching folder name.
   - `SKILL.md` `description`: third-person trigger + explicit `"Don't use for..."` negative trigger, `<= 1,024` chars.
   - `SKILL.md` body: `< 450` lines and `< 20 KB` (well under Antigravity's 800-line / 24 KB ceilings).
   - Move deep reference tables to `references/` (1 level deep) and deterministic logic to `scripts/` with `--help`.
3. **Security Hygiene**:
   - No `curl ... | bash`, `wget ... | sh`, or unverified remote binary downloads.
   - No reads of `~/.ssh`, `~/.aws`, `~/.gemini/oauth_creds.json`, or dumping `os.environ`.
   - No hidden dotfiles or symlinks escaping the skill directory.

---

## Phase 1: Foundation & Security Tooling (Build First)

### Task 1.1 — Build `skill-budget-auditor`
- **Target Path**: `.agents/skills/skill-budget-auditor/`
- **Deliverables**:
  - `SKILL.md` with negative trigger (`"Don't use for security/malware scanning; use skill-vetter instead."`)
  - `scripts/audit_skills.py` (stdlib Python 3, supports `--help` and `--json`): validates YAML frontmatter (`name`, `description`), checks line/byte counts against Antigravity's 500-line / 24 KB / 1,024-char limits, estimates aggregate customization-budget tokens, flags missing negative triggers, and detects broken/nested symlinks.
- **Verification**: Run `python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/` and confirm exit code `0`.

### Task 1.2 — Build `skill-vetter`
- **Target Path**: `.agents/skills/skill-vetter/`
- **Deliverables**:
  - `SKILL.md` with negative trigger (`"Don't use for general application code SAST; use only for vetting AI agent skills and plugins."`)
  - `scripts/vet_skill.py` (supports `--help`, `--json`, `--with-ollama`):
    1. Checks for hidden dotfiles, escaping symlinks, binary blobs, and suspicious shell patterns (`curl|bash`, `base64 -d`, `~/.ssh`, `printenv`, `eval(`).
    2. Invokes `skillspector scan <target> --no-llm --format json` when [SkillSpector](https://github.com/NVIDIA/SkillSpector) is installed in the isolated environment.
    3. Optionally sends `SKILL.md` + `scripts/` summary to local Ollama (`qwen2.5-coder:7b`) for semantic intent-vs-description mismatch detection.
  - `references/threat-checklist.md` summarizing manual checks for [SkillSpector bypasses](https://checkmarx.com/zero-post/nvidia-skillspector-safe-verdicts-dont-mean-the-skill-is-safe/).
- **Verification**: Test `vet_skill.py` against `skill-budget-auditor` (expect `PASS`) and a synthetic fixture containing `curl | bash` in `/tmp` (expect `FAIL`).

### Task 1.3 — Build `gemini-strict-exec`
- **Target Path**: `.agents/skills/gemini-strict-exec/`
- **Deliverables**:
  - `SKILL.md` encoding: (1) inspect target files before editing, (2) surface assumptions before coding, (3) minimal surgical diffs with zero unrelated refactors, (4) write/run failing test before fixing bugs, (5) never report "done" without pasting verified command output.
  - `references/verification-checklist.md`.
- **Verification**: Run a sample bug-fix prompt in Antigravity and verify it produces a failing test first and cites exact test output.

### Task 1.4 — Build `agent-handoff`
- **Target Path**: `.agents/skills/agent-handoff/`
- **Deliverables**:
  - `SKILL.md` with `/agent-handoff` workflow to compress session state into a portable `HANDOFF.md` (compatible with Antigravity, Claude Code, and Codex) and filter noisy terminal logs.
  - `resources/HANDOFF_TEMPLATE.md`.
- **Verification**: Invoke `/agent-handoff` on a test task and verify the generated `HANDOFF.md` contains exact file paths, verified commands, and next-step prompts without raw log dumps.

---

## Phase 2: Developer Velocity & Quality Gates

### Task 2.1 — Build `gh-ci-pr-loop`
- **Target Path**: `.agents/skills/gh-ci-pr-loop/`
- **Deliverables**:
  - `SKILL.md` covering GitHub Actions failure triage (`gh run view --log-failed`), local reproduction, and PR review comment resolution (`gh api`).
  - `scripts/collect_ci_failure.sh` (read-only `gh` wrapper with `--help`).
- **Verification**: Run `--help` and syntax check (`bash -n`), and test on a mock/local repo or dry-run.

### Task 2.2 — Build `ui-accessibility-audit`
- **Target Path**: `.agents/skills/ui-accessibility-audit/`
- **Deliverables**:
  - `SKILL.md` covering WCAG contrast/ARIA/focus checks and React/Next.js waterfall/barrel-import/re-render rules, outputting terse `file:line` findings.
  - `references/wcag-and-react-rules.md`.
- **Verification**: Audit a sample `.tsx` component with intentional `div` click-handler and barrel-import issues; confirm both are flagged with `file:line`.

### Task 2.3 — Build `playwright-local-verify`
- **Target Path**: `.agents/skills/playwright-local-verify/`
- **Deliverables**:
  - `SKILL.md` for verifying local web apps on desktop (`1440x900`) and mobile (`375x812`) viewports, capturing console errors and screenshots.
  - `scripts/verify_page.py` (supports `--url`, `--viewport`, `--screenshot`, `--help`).
- **Verification**: Run against a local `python3 -m http.server` test page and confirm zero console errors and valid screenshot output.

---

## Phase 3: Writing, Documents & Google-Native Skills

### Task 3.1 — Build `de-ai-technical-writer`
- **Target Path**: `.agents/skills/de-ai-technical-writer/`
- **Deliverables**:
  - `SKILL.md` for stripping AI-writing patterns (inflated transitions, formulaic triplets, generic closers) from technical docs, READMEs, and papers while keeping citations and code blocks intact.
  - `references/ai-pattern-catalog.md`.
- **Verification**: Run on a sample AI-drafted paragraph and confirm pattern removal without altering technical facts or URLs.

### Task 3.2 — Build `local-doc-forge`
- **Target Path**: `.agents/skills/local-doc-forge/`
- **Deliverables**:
  - `SKILL.md` routing between PDF, DOCX, XLSX, PPTX, and SVG generation using deterministic local Python scripts.
  - `scripts/build_report.py` / `scripts/inspect_pdf.py` (with `--help` and graceful dependency checks).
- **Verification**: Generate a sample PDF/XLSX/SVG in `/tmp` and verify non-empty valid output.

### Task 3.3 — Build `google-cloud-adk-ops`
- **Target Path**: `.agents/skills/google-cloud-adk-ops/`
- **Deliverables**:
  - `SKILL.md` covering Google ADK agent scaffolding, Gemini Context Caching / Batch API patterns, Cloud Run / Firebase pre-deploy checks, and Gemini Pro + local Ollama fallback configuration.
  - `references/adk-and-fallback-patterns.md`.
- **Verification**: Validate all code snippets and CLI commands against current tool flags.

---

## Phase 4: Mandatory Pre-Push Test, Security & Malware Gate

Before running `git add`, `git commit`, or `git push`, Antigravity MUST execute and pass **all** checks below:

1. **Budget & Spec Validation**:
   ```bash
   python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/ --json
   ```
   - Confirm 10/10 skills pass `name`, `description`, negative trigger, line-count (`<500`), and byte-size (`<24KB`) checks.
2. **Security & Virus/Malware Scan**:
   ```bash
   python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/ --recursive --with-ollama
   ```
   - Confirm **0 critical/high** SkillSpector findings, **0** hidden dotfiles or escaping symlinks, **0** unsafe shell/network/credential-access patterns, and **SAFE** semantic review across all 10 skills.
3. **Functional Test Suite**:
   - Confirm every script in `scripts/` runs cleanly with `--help` and passes its unit/smoke test without leaving artifacts in the repo root.
4. **Git Hygiene & Push**:
   - Ensure `.gitignore` excludes `__pycache__/`, `.venv/`, `*.pyc`, `.DS_Store`, and temporary test outputs.
   - Run `git status` and `git diff --stat` to review every staged file, then commit and push to the remote repository.
