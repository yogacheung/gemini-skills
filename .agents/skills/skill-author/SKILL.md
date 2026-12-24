---
name: skill-author
description: Guides authoring new agentskills.io-compliant Antigravity skills under .agents/skills/ with proper YAML frontmatter, explicit negative triggers, --help-documented deterministic scripts, progressive disclosure references, and mandatory post-build audit_skills.py and vet_skill.py verification. Don't use for auditing existing skills (use skill-budget-auditor or skill-vetter instead).
---

# Skill Author

Use this skill when designing and scaffolding a new Agent Skill for Google Antigravity and other `agentskills.io`-compatible coding agents.

## Authoring Workflow

1. **Scope & Naming**:
   - Choose a lowercase, hyphen-separated folder name (`<= 64` chars) that matches frontmatter `name` exactly (e.g., `.agents/skills/<skill-name>/SKILL.md`).
   - Write a third-person `description` (`<= 1,024` chars) that states **what** the skill does, **when** to trigger it, and an explicit `"Don't use for..."` negative trigger pointing to neighboring skills.
2. **Progressive Disclosure Layout**:
   - Keep `SKILL.md` concise (`< 450` lines and `< 20 KB`, well below Antigravity's 500-line / 24 KB ceilings).
   - Move deep checklists, schemas, and code patterns to `references/` (1 level deep).
   - Move static templates to `resources/`.
   - Move deterministic parsing, linting, scanning, or generation logic to `scripts/` with `--help` and `--json` support.
3. **Start From the Bundled Template & Behavioral Rigor Patterns**:
   - Use [resources/SKILL_TEMPLATE.md](resources/SKILL_TEMPLATE.md) as the baseline structure for `SKILL.md`.
   - Ground instructions in real failure modes and concrete commands rather than generic prose ("follow best practices").
   - For execution, review, or multi-step workflow skills, include a compact **Anti-Rationalization Table** (`Excuse | Rebuttal`) closing common LLM shortcuts and an **Evidence-Backed Verification Gate** requiring objective command/artifact proof plus an explicit scoping statement.
4. **Security & Hygiene Built In**:
   - Never include piped remote-shell installers, hidden dotfiles, escaping symlinks, binary blobs, or reads of sensitive user credential directories.
   - Ensure helper scripts never leave `__pycache__/` or temporary artifacts inside the skill directory.
5. **Mandatory Post-Build Verification Gate**:
   - Run the budget and spec auditor:
     ```bash
     python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/<skill-name>
     ```
   - Run the layered security and semantic vetter:
     ```bash
     python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/<skill-name> --with-ollama
     ```
   - Run `--help` and a smoke test on every script in `scripts/`.
   - Only consider the new skill ready when both `audit_skills.py` and `vet_skill.py` exit `0`.
