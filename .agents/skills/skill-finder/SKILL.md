---
name: skill-finder
description: Searches local skill directories, installed collections, and external skill registries to find useful, task-relevant, spec-compliant, and security-vetted Agent Skills while filtering out unsafe, bloated, or negative-trigger-mismatched candidates. Don't use for deep standalone malware audits of a single known skill (use skill-vetter) or authoring a new skill from scratch (use skill-author).
---

# Skill Finder

Use this skill when the user wants to discover which existing or community Agent Skills best fit a specific task—filtering out unsafe, bloated, broken, or out-of-scope candidates before recommending or installing them.

## 1. Search Local & Installed Skills First

Run the bundled stdlib Python finder to rank task-relevant skills while automatically enforcing spec compliance, budget ceilings, negative-trigger filtering, and static safety checks:

```bash
# Find top safe, issue-free skills matching a task description
python3 .agents/skills/skill-finder/scripts/find_skills.py \
  --query "lint postgresql migrations and check RLS policies" \
  --roots .agents/skills

# Search multiple local directories with JSON output
python3 .agents/skills/skill-finder/scripts/find_skills.py \
  --query "fix failing github actions ci" \
  --roots .agents/skills /path/to/another/skills-dir \
  --top 5 --json

# List all verified safe, issue-free skills across roots
python3 .agents/skills/skill-finder/scripts/find_skills.py --list-all --roots .agents/skills
```

Run `--help` to inspect all flags (`--query`, `--roots`, `--top`, `--min-score`, `--include-unsafe`, `--list-all`, `--json`).

## 2. Search External Registries When Local Matches Are Missing

If no local skill scores well for the user's task:
1. Search the Agent Marketplace (`search_marketplace`) using 1–3 concise capability keywords.
2. When checking external GitHub or `skills.sh` repositories, inspect `SKILL.md` and `scripts/` before recommending installation.

## 3. Apply the 4-Gate Quality & Safety Rubric

Evaluate every candidate against [references/evaluation-rubric.md](references/evaluation-rubric.md):
1. **Task Relevance**: Positive description matches the user's concrete task and stack.
2. **Negative-Trigger Fit**: The task does **not** fall inside the skill's `"Don't use for..."` exclusion clause.
3. **Spec & Budget Hygiene**: Valid frontmatter, `< 500` lines, `< 24 KB`, explicit negative trigger, lean metadata token cost.
4. **Layered Security**: Zero hidden dotfiles, escaping symlinks, binary blobs, hidden Unicode, or unsafe shell/credential patterns. Run `skill-vetter` (with SkillSpector + optional Ollama) on any newly downloaded third-party skill before installing.

## 4. Present Recommendations Clearly

Return the top 1–5 verified matches in a concise table showing:
- Skill name & slash trigger (`/skill-name`)
- Why it matches the task (1 sentence)
- Estimated metadata token cost & verification status (`SAFE / SPEC-OK`)
- Note any candidates rejected due to safety issues or negative-trigger conflicts, and never auto-install external skills without user approval.
