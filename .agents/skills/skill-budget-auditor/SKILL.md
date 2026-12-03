---
name: skill-budget-auditor
description: Audits Agent Skills under .agents/skills/ or global skill directories for Antigravity YAML frontmatter compliance, negative trigger coverage, 500-line/24 KB size limits, 1,024-char descriptions, 20,000-token customization budget usage, and broken or nested symlinks. Don't use for security/malware scanning; use skill-vetter instead.
---

# Skill Budget Auditor

Use this skill to validate Agent Skills against the [Agent Skills specification](https://agentskills.io/specification) and Google Antigravity's runtime ceilings before installing, editing, or committing skills.

## When to Run

- After creating or editing any `SKILL.md` file.
- Before committing skills to a monorepo or symlinking them into a global Antigravity skills directory.
- When diagnosing why a skill is evicted to name-only or truncated in Antigravity.

## Deterministic Audit Script

Run the bundled stdlib Python 3 auditor instead of manually counting lines, bytes, or tokens:

```bash
python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/
```

For machine-readable output (CI, pre-push gates, or downstream tooling):

```bash
python3 .agents/skills/skill-budget-auditor/scripts/audit_skills.py .agents/skills/ --json
```

Run `--help` to inspect configurable thresholds (`--max-lines`, `--max-bytes`, `--max-desc-chars`, `--budget-tokens`, `--strict`).

## Checks Performed

| Check | Threshold / Rule | Failure Mode Prevented |
| :--- | :--- | :--- |
| Frontmatter `name` | `^[a-z0-9]+(?:-[a-z0-9]+)*$`, `<= 64` chars, matches folder name | Skill discovery failure |
| Frontmatter `description` | Required, `<= 1,024` chars | Description truncation |
| Negative trigger | Explicit `"Don't use..."` / `"Do not use..."` clause in `description` | Overlapping skill misfires |
| `SKILL.md` line count | `< 500` lines (warn at `>= 450`, hard Antigravity read ceiling is 800) | Partial reads & context bloat |
| `SKILL.md` byte size | `< 24 KB` (24,576 bytes; warn at `>= 20 KB`) | Preloaded body truncation |
| Symlink hygiene | No broken, nested, or root-escaping symlinks | Broken skill resolution |
| Aggregate token budget | Sum of `name` + path + `description` tokens `<= 20,000` | Silent eviction to name-only |

## Remediation Workflow

1. Run `audit_skills.py <target>` and inspect all `FAIL` and `WARN` items.
2. If `SKILL.md` exceeds 450 lines or 20 KB, move reference tables to `references/` (1 level deep) and move deterministic logic to `scripts/` with `--help`.
3. If a negative trigger is missing, append a concise `"Don't use for ...; use <alternative> instead."` sentence to `description` while staying under 1,024 chars.
4. If aggregate metadata tokens approach 20,000, tighten descriptions or uninstall unused skills from active scope.
5. Re-run `audit_skills.py` and confirm exit code `0`.
