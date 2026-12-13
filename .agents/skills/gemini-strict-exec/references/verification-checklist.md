# Strict Execution Verification Checklist

Run through this checklist before reporting any coding task complete.

## Pre-Edit & Decision Ladder Gate

- [ ] Target source files, tests, and all direct callers (`grep`) were read before editing.
- [ ] Non-obvious assumptions were explicitly stated (and ambiguities clarified with the user).
- [ ] Existing codebase helpers, stdlib, or installed dependencies were used before writing new code.
- [ ] No speculative abstractions, unrequested options/flags, or unnecessary new dependencies were added.

## Never-Cut & Bug-Fix TDD Gate

- [ ] Validation at trust boundaries, data-loss error handling, security, and accessibility remain intact.
- [ ] Any deliberate safe shortcut is documented with `shortcut: <known limit>, <when to upgrade>`.
- [ ] For bug fixes: a minimal reproduction test failed **before** the edit and passed **after** the fix.

## Diff Hygiene Gate

- [ ] `git diff` contains only changes required by the request (deletion preferred over addition).
- [ ] No unrelated formatting, import shuffling, comment churn, or stray temporary files remain.

## Post-Edit Verification Gate

- [ ] Reproduction, regression, type-check, or linter commands ran **after the final edit** and exited `0`.
- [ ] Exact command lines, exit codes, and summary output lines are included in the final response.
- [ ] Skipped checks and remaining risks are disclosed in 1–2 concise lines.
