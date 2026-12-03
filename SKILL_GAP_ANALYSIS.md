# Claude & Codex vs. Gemini (Antigravity) Skills: Gap Analysis

## 1. Executive Summary

Both **Claude Code** and **OpenAI Codex** benefit from mature, high-signal skill ecosystems built around the open [Agent Skills standard](https://agentskills.io/specification). Meanwhile, Google retired personal Gemini CLI access in June 2026 and consolidated individual and Pro/Ultra developers onto **Antigravity** (App, CLI, and IDE), which supports `SKILL.md` natively via `.agents/skills/` and `~/.gemini/config/skills/` ([David Bitton](https://www.davidmbitton.com/blog/gemini-cli-vs-claude-code/), [Antigravity Skills Docs](https://antigravity.google/docs/skills/)).

While community repositories such as [rmyndharis/antigravity-skills](https://github.com/rmyndharis/antigravity-skills) (307 ported skills) and [nicolasestrem/antigravity-gemini-skills](https://github.com/nicolasestrem/antigravity-gemini-skills) (50+ exported skills) have ported many Claude Code prompts, **raw ports leave critical gaps**:
1. **Execution & Instruction-Following Discipline**: Developers migrating from Claude Code/Codex report Gemini/Antigravity skipping steps, breaking JSON/module wiring, or over-editing unrelated code ([r/GeminiCLI](https://www.reddit.com/r/GeminiCLI/comments/1q78k8c/gemini_cliantigravity_vs_claude_code_vs_codex_cli/)).
2. **Customization-Budget Awareness**: Antigravity enforces a strict **20,000-token aggregate customization budget** across all active skills, subagents, workflows, and MCP tools, evicting verbose skills to name-only entries ([Antigravity Skills Docs](https://antigravity.google/docs/skills/)).
3. **Security & Supply-Chain Vetting**: NVIDIA's research for [SkillSpector](https://ai.miraheze.org/wiki/SkillSpector) found that **26.1%** of 31,000+ community skills contained at least one vulnerability and **5.2%** showed likely malicious intent—yet Antigravity workflows lack a built-in pre-install/pre-push security gate.
4. **Google-Native & Local-Hybrid Tooling**: Neither Claude/Codex nor existing Antigravity repos offer strong skills for Google ADK, Gemini Context Caching/Batch APIs, Cloud Run/Firebase verification, or Gemini Pro + local Ollama fallback routing.

---

## 2. Benchmark: Popular Claude Code & Codex Skills

The table below synthesizes the most widely adopted skills across Claude Code and OpenAI Codex in 2026, based on GitHub star counts and independent testing from [Firecrawl](https://www.firecrawl.dev/blog/best-claude-code-skills), [Bright Data](https://brightdata.com/blog/ai/best-codex-skills), and [AGNT](https://agnt.gg/articles/agents/100-best-claude-code-skills):

| Category | Popular Claude / Codex Skill | Adoption / Benchmark Signal | Current Status on Gemini / Antigravity |
| :--- | :--- | :--- | :--- |
| **Coding Guardrails** | [Andrej Karpathy's Guidelines](https://github.com/multica-ai/andrej-karpathy-skills) | 232k+ stars; prevents scope creep & silent assumptions | Generic `CLAUDE.md` ports exist; not tuned for Antigravity rules/skills |
| **SDLC & TDD** | [obra/superpowers](https://github.com/obra/superpowers) (`brainstorming`, `writing-plans`, `test-driven-development`, `systematic-debugging`) | 317k+ stars; enforces failing-test-first & subagent review | Antigravity has `/plan` & `/swarm`, but lacks strict TDD gate enforcement |
| **Pre-Build Interview** | [mattpocock/skills](https://www.firecrawl.dev/blog/best-claude-code-skills) (`grill-me`, `grilling`) | 323k+ stars (repo), 1.1M+ installs; stress-tests specs | Antigravity 2.0 added `/grill-me`, but lacks codebase-aware decision-tree templates |
| **Session Continuity** | [mattpocock/skills](https://www.firecrawl.dev/blog/best-claude-code-skills) (`handoff`), [Context Mode](https://github.com/mksglu/context-mode) | 21k+ stars (`context-mode`); filters shell noise & restores state | **Missing** native Antigravity cross-agent handoff (Antigravity ↔ Claude ↔ Codex) |
| **Token Efficiency** | [Caveman](https://github.com/juliusbrussee/caveman) | 100k+ stars; ~65% output token reduction, ~46% rule compression | CLI proxy supports Gemini CLI, but **missing** Antigravity skill-budget compressor |
| **Security & Supply Chain** | [Trail of Bits Skills](https://github.com/trailofbits/skills) (`supply-chain-risk-auditor`), [OpenAI `security-best-practices`](https://brightdata.com/blog/ai/best-codex-skills) | 8.1k+ stars; Semgrep/CodeQL & CVE lockfile auditing | **Missing** integrated SkillSpector + Semgrep/OSV + dotfile/hook vetting skill |
| **Frontend & UI Quality** | [Anthropic `frontend-design`](https://github.com/anthropics/skills), [Vercel `agent-skills`](https://github.com/vercel-labs/agent-skills), [Impeccable](https://brightdata.com/blog/ai/best-codex-skills) | 34k+ stars (Vercel), 133k+ weekly installs (`web-design-guidelines`) | Partial ports exist; **missing** unified WCAG + React/Next.js performance audit gate |
| **Real Browser E2E** | [Playwright CLI](https://brightdata.com/blog/ai/best-codex-skills), Anthropic `webapp-testing` | Top-ranked in Codex live tests for real viewport/DOM checks | Antigravity has `/browser`, but **missing** headless CI/Playwright regression skill |
| **Office & Documents** | [Anthropic `docx`, `pdf`, `pptx`, `xlsx`](https://github.com/anthropics/skills) | 203k+ stars (`anthropics/skills`, Apache 2.0) | **Missing** clean, locally runnable Antigravity-native Python document/SVG pipelines |
| **Writing & Academic** | [Humanizer](https://www.reddit.com/r/ClaudeAI/comments/1s3i8nc/the_humanizer_a_claude_skill_that_catches_ai/), [K-Dense Scientific Skills](https://agnt.gg/articles/agents/100-best-claude-code-skills) | 68.7k stars (`humanizer`), 57k stars (`scientific-agent-skills`) | **Missing** de-AI technical/academic writing & LaTeX/PC-review skill |
| **Live Web & Docs** | [Firecrawl Developer Index](https://www.firecrawl.dev/blog/best-claude-code-skills), [Bright Data Skills](https://brightdata.com/blog/ai/best-codex-skills) | #1 in Codex web-data benchmarks; structured SERP/scrape | **Missing** lightweight, keyless/local-first primary-source & arXiv/GitHub fetcher |
| **GitHub CI & PRs** | OpenAI `gh-fix-ci`, `gh-address-comments` | Automates failing GitHub Actions & PR review loops | **Missing** Antigravity-native `gh` CLI CI-triage & PR-comment skill |

---

## 3. Antigravity Platform Constraints to Design Around

Any new Gemini/Antigravity skill must be engineered for the [official Antigravity Skills runtime](https://antigravity.google/docs/skills/):
- **Directory Scope**: Workspace skills live in `<workspace-root>/.agents/skills/<skill-name>/`; global skills live in `~/.gemini/config/skills/<skill-name>/`. Symlinks must point directly to the folder containing `SKILL.md` (not a parent plugin root) ([TechTown](https://techtown.fr/blog/google-antigravity-gemini-4-argon-how-to-load-global-agents-skills/)).
- **20,000-Token Customization Budget**: Every active skill's `name`, path, and `description` share a 20K-token pool with subagents, workflows, and MCP tools. Verbose descriptions are evicted first.
- **Per-Read & Preload Ceilings**: Keep `SKILL.md` under **500 lines** (hard per-read ceiling: 800 lines / 45 KiB; preloaded body truncation: 24 KB).
- **Negative Triggers Required**: Descriptions must include explicit `"Don't use for..."` clauses to stop overlapping skills from misfiring.
- **Black-Box Scripts**: Deterministic work (parsing, linting, scanning, document building) belongs in `scripts/` with `--help` support so the agent runs them rather than loading source into context.

---

## 4. Top 10 Skills to Build for Gemini / Antigravity

### Tier 1: Core Reliability, Security & Workflow Foundation
1. **`gemini-strict-exec`** (Closes the Karpathy + TDD + Verification gap)
   - *Why*: Fixes Gemini/Antigravity's tendency to skip steps, make unrequested refactors, or claim completion without running tests.
   - *Features*: Inspect-before-edit rule, minimal-diff constraint, failing-test-first check, and mandatory command-output verification before reporting "done".
2. **`skill-vetter`** (Closes the Security & Supply-Chain gap)
   - *Why*: Protects against malicious or vulnerable third-party skills before installation or `git push`.
   - *Features*: Bundled `scripts/vet_skill.py` that checks for hidden dotfiles, escaping symlinks, `curl | bash` patterns, `~/.ssh`/env reads, runs [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) static/YARA checks, and optionally invokes local Ollama semantic review.
3. **`skill-budget-auditor`** (Antigravity-specific optimization)
   - *Why*: Prevents silent skill eviction under Antigravity's 20,000-token customization budget and 24 KB / 800-line limits.
   - *Features*: Deterministic `scripts/audit_skills.py` that validates `agentskills.io` YAML frontmatter, measures byte/line/token budgets, flags missing negative triggers, and checks symlink depth.
4. **`agent-handoff`** (Closes the `handoff` + `context-mode` gap)
   - *Why*: Enables clean context resets and cross-agent delegation (Antigravity ↔ Claude Code ↔ Codex) without losing state or drowning in verbose shell logs.
   - *Features*: Generates a structured `HANDOFF.md` with goal, modified files, verified commands, open blockers, and next-step prompts, plus noisy-log summarization rules.

### Tier 2: Developer Velocity & Quality Gates
5. **`gh-ci-pr-loop`** (Closes the `gh-fix-ci` + `gh-address-comments` gap)
   - *Why*: Automates reading failing GitHub Actions logs via `gh`, reproducing locally, applying minimal fixes, and resolving PR review threads.
6. **`ui-accessibility-audit`** (Closes the Vercel `web-design-guidelines` + `react-best-practices` gap)
   - *Why*: Provides a deterministic WCAG, semantic HTML, focus-state, and React/Next.js waterfall/bundle audit returning actionable `file:line` findings.
7. **`playwright-local-verify`** (Closes the `playwright-cli` / `webapp-testing` gap)
   - *Why*: Gives Antigravity CLI/IDE a repeatable local-server + headless Playwright script (`scripts/verify_page.py`) for desktop/mobile viewport checks, console-error capture, and screenshot verification.

### Tier 3: Writing, Research & Document Pipelines
8. **`de-ai-technical-writer`** (Closes the `humanizer` gap for technical/academic prose)
   - *Why*: Strips AI writing tells (inflated transitions, formulaic triplets, hollow summaries) from READMEs, blogs, and research papers while preserving technical precision and citations.
9. **`local-doc-forge`** (Closes the Anthropic `docx`/`pdf`/`xlsx`/`pptx` local pipeline gap)
   - *Why*: Bundles clean, Apache-compatible Python `scripts/` templates for generating and auditing PDFs, Word docs, Excel workbooks, PowerPoint decks, and vector SVGs locally without Claude-specific sandbox assumptions.

### Tier 4: Google-Native Advantage (Missing in Claude & Codex)
10. **`google-cloud-adk-ops`** (Google-native differentiation)
    - *Why*: Equips Antigravity with verified playbooks and validation scripts for **Google ADK**, **Gemini API context caching / batch jobs**, **Cloud Run / Firebase Studio** deployments, and **Gemini Pro + local Ollama fallback** routing.
