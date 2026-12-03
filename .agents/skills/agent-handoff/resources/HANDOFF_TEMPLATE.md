# Session Handoff

- **Date / Time**: `<YYYY-MM-DD HH:MM TZ>`
- **Source Agent**: `<Antigravity | Claude Code | Codex>`
- **Workspace**: `<absolute-or-repo-root-path>`
- **Git Branch / HEAD**: `<branch-name> (<short-sha>)`

## 1. Goal & Current State

- **Objective**: <1-2 sentences describing the user's end goal.>
- **Completed**:
  - <Concrete milestone 1>
  - <Concrete milestone 2>
- **In Progress / Remaining**:
  - <Exact remaining task 1>
  - <Exact remaining task 2>

## 2. Modified & Key Files

| File Path | Status | Purpose / Notes |
| :--- | :--- | :--- |
| `<relative/path/to/file>` | `modified` / `added` / `read-only` | <1-line summary of change or relevance> |

## 3. Verified Commands & Outcomes (Filtered)

> Only include commands actually executed. No raw log dumps.

- `command`: `<exact command>`
  - `exit_code`: `0`
  - `summary`: `<1-3 concise lines: counts, key metrics, or single root-cause file:line error>`

## 4. Open Blockers, Risks & Decisions

- **Blockers**: <None, or exact blocking error/dependency>
- **Assumptions / Decisions Made**:
  - <Decision 1 and why>
- **Do Not Touch / Constraints**:
  - <Guardrails, e.g., do not commit yet, keep API backward-compatible>

## 5. Next-Step Prompt (Copy-Paste into Fresh Session)

```text
Resume work in <workspace> on branch <branch-name>.
Read HANDOFF.md first. Completed: <brief list>.
Next step: <exact actionable instruction with target file paths and verification command>.
```
