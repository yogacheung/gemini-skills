---
name: agent-handoff
description: Compresses active coding session state into a portable HANDOFF.md compatible with Antigravity, Claude Code, and OpenAI Codex while filtering noisy terminal logs, preserving exact file paths, verified commands, open blockers, and copy-paste next-step prompts. Don't use for long-term repository documentation, CHANGELOG entries, or ADRs.
---

# Agent Handoff (`/agent-handoff`)

Use this skill when resetting context, switching between agents (Antigravity, Claude Code, Codex), or pausing a multi-step engineering session so the next agent can resume with zero guesswork and minimal token overhead.

## Workflow

1. **Collect Ground Truth (Do Not Guess)**:
   - Run `git status --short` and `git diff --stat` (when inside a git repo) to capture exact modified and untracked file paths.
   - Review the last verified build, test, or lint commands and their exit codes.
2. **Filter Noisy Terminal Logs**:
   - **Never** paste raw multi-hundred-line terminal dumps, progress bars, stack trace duplicates, or package-manager download logs into `HANDOFF.md`.
   - Condense every command result to: exact command, exit code, and 1–3 high-signal lines (e.g., `14 passed, 1 failed` + the single root-cause error line with `file:line`).
3. **Render `HANDOFF.md` from Template**:
   - Follow the exact section structure in [resources/HANDOFF_TEMPLATE.md](resources/HANDOFF_TEMPLATE.md).
   - Write to `HANDOFF.md` in the workspace root (or the path specified by the user).
   - Keep `HANDOFF.md` under 150 lines so any receiving agent loads it cheaply.
4. **Verify Portability**:
   - Use workspace-relative paths (or explicit absolute paths when outside the repo) so Antigravity, Claude Code, and Codex can all open files immediately.
   - Omit tool-specific internal IDs, chat-only references, or implicit "as discussed above" phrasing.
   - Include a self-contained **Next-Step Prompt** block that can be pasted directly into a fresh session.

## Log-Filtering Rules

| Raw Output Type | Keep in `HANDOFF.md` | Discard |
| :--- | :--- | :--- |
| Test runner output | Exact command, exit code, pass/fail totals, failing test name + 1-line assertion | Passed test traces, ANSI color codes, setup banners |
| Compiler / linter | `file:line` + error code + single-line message (deduplicated) | Repeated cascading errors, verbose AST dumps |
| Package / build logs | Final status + exact missing dep or failing step | Download progress bars, cached layer lists |
| Git state | `branch`, `HEAD` short SHA, `git diff --stat` summary | Full raw patch text |

## Completion Check

Before finishing `/agent-handoff`, confirm `HANDOFF.md` contains:
- Clear one-paragraph **Goal & Current State**
- Exact **Modified / Relevant File Paths**
- **Verified Commands & Compact Outcomes** (exit codes included, no raw log dumps)
- **Open Blockers / Decisions**
- Copy-pasteable **Next-Step Prompt**
