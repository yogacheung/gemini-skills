---
name: agent-handoff
description: Compresses active coding session state into a portable HANDOFF.md, performs periodic/pre-compaction conversation wrap-ups, preserves durable memories and active skill ledgers without losing context, and filters noisy terminal logs to save tokens. Don't use for long-term repository documentation, CHANGELOG entries, or ADRs.
---

# Agent Handoff & Context Wrap-Up (`/agent-handoff`)

Use this skill periodically during long sessions, before context compaction, or when switching agents (Antigravity, Claude Code, Codex) so no memories, decisions, or active skills are lost while keeping token usage lean.

## Workflow

1. **Collect Ground Truth (Low-Token Inspection)**:
   - Run `git status --short` and `git diff --stat` instead of reading full diffs or unchanged files.
   - Use targeted `grep` or line-range reads rather than loading entire large files.
2. **Flush Durable Records & Memories First (Never Overwrite History)**:
   - Append/update enduring facts, user constraints, verified metrics, and architectural decisions in `MEMORY.md` (or `project-state.json`) **without deleting prior records**.
   - Record all skills activated this session in the **Active Skill Ledger** so a resumed or compacted session re-reads their `SKILL.md` paths in `<50` tokens.
3. **Filter Noisy Logs & Save Tokens Without Losing Meaning**:
   - **Never** paste raw multi-hundred-line terminal dumps, progress bars, or full stack traces into `HANDOFF.md` or chat.
   - Condense every command result to: exact command, exit code, and 1–3 high-signal lines (e.g., `14 passed, 1 failed` + single `file:line` root cause).
   - Strip conversational filler/preambles; keep code, commands, paths, constraints, and error messages **100% verbatim**.
4. **Render `HANDOFF.md` (<150 Lines)**:
   - Use [resources/HANDOFF_TEMPLATE.md](resources/HANDOFF_TEMPLATE.md) and write to `HANDOFF.md` (or user-specified path).
   - Include a self-contained **Next-Step Prompt** with explicit workspace-relative paths.

## Log-Filtering Rules

| Raw Output Type | Keep in `HANDOFF.md` | Discard |
| :--- | :--- | :--- |
| Test runner output | Exact command, exit code, pass/fail totals, failing test + 1-line assertion | Passed test traces, ANSI codes, setup banners |
| Compiler / linter | `file:line` + error code + single-line message (deduplicated) | Repeated cascading errors, verbose AST dumps |
| Package / build logs | Final status + exact missing dep or failing step | Download progress bars, cached layer lists |
| Git state | `branch`, `HEAD` short SHA, `git diff --stat` summary | Full raw patch text |

## Completion Check

Confirm `MEMORY.md` / `project-state.json` preserved prior records, `HANDOFF.md` includes the **Active Skill Ledger**, **Goal & Current State**, **Modified Files**, **Filtered Command Outcomes**, **Decisions/Blockers**, and **Next-Step Prompt**.
