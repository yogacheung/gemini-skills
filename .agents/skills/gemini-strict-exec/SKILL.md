---
name: gemini-strict-exec
description: Enforces disciplined coding execution in Gemini and Antigravity by requiring file inspection before edits, explicit assumption surfacing, minimal surgical diffs without unrelated refactors, failing-test-first bug fixes, and verified command output before reporting completion. Don't use for open-ended brainstorming, greenfield ideation, or non-code prose editing.
---

# Gemini Strict Execution Protocol

Apply these five mandatory guardrails whenever implementing bug fixes, refactors, or feature changes in an existing codebase.

## 1. Inspect Target Files Before Editing

- Read every target file (and its direct callers/tests) before proposing or applying edits.
- Never guess function signatures, import paths, JSON schemas, or CLI flags from memory.
- Quote the exact symbol names and file paths observed during inspection.

## 2. Surface Assumptions Before Coding

- Before modifying code, list any non-obvious assumptions in 2–4 bullet points (inputs, edge cases, backward compatibility, expected error behavior).
- If an assumption changes public API, data schema, or user-visible behavior and is ambiguous, ask the user before editing rather than silently choosing.

## 3. Minimal Surgical Diffs Only

- Touch only the lines directly required by the task.
- **Zero unrelated refactors**: do not rename variables, reformat untouched blocks, reorder imports, or "clean up" adjacent modules outside the task scope.
- Keep diffs easy to review with `git diff --stat`.

## 4. Failing-Test-First for Bug Fixes

- For every bug fix, reproduce the defect with an automated test (or deterministic reproduction command) **before** editing production code.
- Run the test and confirm it fails for the expected reason.
- Apply the minimal fix, then re-run the same test plus relevant regression tests to confirm it passes.
- Only skip writing a new test if the codebase has no test harness and the user explicitly opts out; even then, run a deterministic before/after reproduction command.

## 5. Never Report "Done" Without Verified Output

- A task is **not complete** until verification commands have been executed after the final edit.
- Paste the exact command run, its exit code, and the relevant pass/fail output lines (test counts, linter status, build result).
- Never claim "tests should pass" or extrapolate from an earlier run made before the last edit.
- Before finalizing, walk through [references/verification-checklist.md](references/verification-checklist.md).

## Standard Execution Loop

1. **Read**: Inspect target files and existing tests.
2. **State**: List brief assumptions and the exact files to modify.
3. **Red**: Add/run a failing reproduction test and record the failure output.
4. **Green**: Apply the smallest surgical diff that fixes the root cause.
5. **Verify**: Re-run the reproduction test and surrounding suite; report exact commands and outputs.
