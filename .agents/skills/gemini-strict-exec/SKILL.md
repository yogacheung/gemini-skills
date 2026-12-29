---
name: gemini-strict-exec
description: Enforces disciplined "lazy senior dev" coding execution in Gemini and Antigravity—inspecting callers first, climbing a minimal decision ladder (reuse/stdlib before new code or deps), never cutting validation/error-handling/security/accessibility, failing-test-first bug fixes, and verified command output before reporting completion. Don't use for open-ended brainstorming, greenfield ideation, or non-code prose editing.
---

# Gemini Strict Execution Protocol

Write only the code the task needs—never golfed, never over-engineered—and never cut safety, validation, security, or accessibility.

## 1. Inspect Callers & Target Files First

- Read every target file, its tests, and `grep` every caller of shared functions before editing.
- On medium/large repos (`>= 15` files), use `codebase-graphify` (`impact` / `query`) to trace upstream callers and blast radius before reading targeted line slices.
- Never guess function signatures, import paths, schemas, or CLI flags from memory.
- List 2–4 brief assumptions before coding; ask if a public API or schema change is ambiguous.

## 2. Climb the Decision Ladder (Stop at the First Working Rung)

1. **Skip unrequested scope**: No speculative flags, wrappers, config, or "for later" abstractions (name skipped extras in one line).
2. **Reuse the codebase**: Use existing helpers, components, and conventions before writing new ones.
3. **Prefer stdlib & platform features**: Use built-ins over custom code or new dependencies.
4. **Use installed dependencies**: Never add a new dependency for a few lines of logic.
5. **Minimum readable diff**: Deletion beats addition; keep existing layers/structure; never write unreadable one-liners.

## 3. Hard "Never Cut" Floor & Shortcut Ledger

- **Never cut**: validation at trust boundaries, error handling preventing data loss, security, accessibility, or explicit user requirements.
- Mark any deliberate, safe shortcut with a one-line comment: `shortcut: <known limit>, <when to upgrade>`.

## 4. Failing-Test-First for Bug Fixes

- Reproduce the defect with a failing test (or deterministic command) **before** editing production code; fix the root cause once in shared code, then re-run tests to confirm green.

## 5. Token & Context Hygiene (Without Cutting Meaning)

- Read targeted line ranges (`grep` + line slices) instead of dumping entire large files, and filter noisy test/build output (`--tb=short`, `| tail -20`).
- Keep replies direct and filler-free while preserving exact symbols, commands, error lines, and safety checks.

## 6. Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "This change is too small to need a test or caller check." | Small unverified edits cause silent contract breaks; grep callers and run the relevant check anyway. |
| "I'll add validation, error handling, or accessibility later." | Deferred safety never happens; meet the Never-Cut floor before calling the slice done. |
| "The code looks right by inspection—no need to re-run." | Inspection is not verification; run the command after the final edit and cite exact output. |
| "That failing test is probably flaky or unrelated." | Never dismiss a failure without root-cause proof; isolate or report it explicitly. |

## 7. Evidence-Backed Verification Gate

- Run verification commands **after the final edit** and cite exact commands, exit codes, and pass/fail lines (walk through [references/verification-checklist.md](references/verification-checklist.md)).
- Never claim "looks good" or "should pass" without command output; end with an **explicit scoping statement** listing what was checked, anything skipped, and any known risk.
