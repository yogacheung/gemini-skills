---
name: your-skill-name
description: Concise third-person summary of what this skill does and when to use it (<= 1,024 chars). Don't use for <out-of-scope tasks> (use <other-skill> instead).
---

# Your Skill Title

One-sentence overview of the workflow this skill standardizes.

## Workflow

1. **Inspect**: Read target files or gather read-only context before making changes.
2. **Execute**: Follow the core steps or invoke the bundled deterministic script:
   ```bash
   python3 .agents/skills/your-skill-name/scripts/your_script.py <target> --json
   ```
3. **Verify (Evidence Gate)**: Run concrete verification commands, cite exact exit codes/outputs, and include an explicit scoping statement of what was checked or skipped.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "<Common shortcut excuse>" | "<Mandatory non-negotiable rebuttal>" |

## References & Resources

- Deep rules or templates: `references/<topic>.md` (keep 1 level deep).
- Static templates: `resources/<template>.md`.

## Guardrails

- Keep diffs minimal and non-destructive by default.
- Never hardcode secrets or leave temporary files in the workspace.
