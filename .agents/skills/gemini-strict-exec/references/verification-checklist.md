# Strict Execution Verification Checklist

Run through this checklist before reporting any coding task complete.

## Pre-Edit Gate

- [ ] Target source files and direct callers were read in full or across all relevant sections.
- [ ] Existing tests and test runner commands were identified (not guessed).
- [ ] Non-obvious assumptions were explicitly stated (and ambiguities clarified with the user).

## Bug-Fix TDD Gate

- [ ] A minimal reproduction test was written or identified **before** modifying implementation code.
- [ ] The reproduction test was executed and observed failing for the exact reported defect.
- [ ] The failing test output was captured before applying the fix.

## Diff Hygiene Gate

- [ ] `git diff` contains only changes required by the request.
- [ ] No unrelated formatting, import shuffling, comment churn, or speculative refactors were introduced.
- [ ] No stray temporary files, debug print statements, or untracked artifacts remain in the repository.

## Post-Edit Verification Gate

- [ ] The reproduction test was re-run **after the final edit** and exited `0`.
- [ ] Relevant regression tests, type checks, or linters were run after the final edit.
- [ ] Exact command lines, exit codes, and summary output lines are included in the final response.
- [ ] Any check that could not be run (and why) is explicitly disclosed rather than omitted.
