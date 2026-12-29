---
name: systematic-debugging
description: Guides root-cause-first debugging through minimal reproduction scripts, input and state isolation, git log and git bisect regression checks, falsifiable hypotheses before editing, and regression-test verification. Don't use for greenfield feature architecture or routine style refactors (use gemini-strict-exec instead).
---

# Systematic Debugging

Use this skill when investigating non-trivial bugs, flaky tests, regressions, or production incidents where guessing and shotgun-editing wastes time or masks the real defect.

## The Five-Phase Debugging Protocol

1. **Reproduce Reliably First**:
   - Capture the exact command, inputs, environment/config, and full error output.
   - Shrink the failure into the smallest deterministic reproduction script or unit test that fails on demand.
   - If you cannot reproduce the bug yet, add targeted structured logging or assertions—do **not** edit production logic speculatively.
2. **Isolate State & Inputs**:
   - Bisect the failure boundary: separate input parsing, state mutation, external I/O, and concurrency/timing.
   - Compare a known-good input/commit against the failing case to narrow the diff surface.
   - On multi-module repos (`>= 15` files), use `codebase-graphify` (`path` / `impact`) to trace the shortest dependency chain between entry point and mutated state instead of blind grepping.
3. **Check Regression History (`git log` / `git bisect`)**:
   - Inspect recent commits touching the failing module (`git log -n 10 --oneline -- <path>`).
   - When a previously passing test or behavior regressed, run `git bisect` with a deterministic exit-code script to pinpoint the exact introducing commit.
4. **Form a Falsifiable Hypothesis Before Editing**:
   - Write down one concrete sentence: *"The failure occurs because `<mechanism>` at `<file:line>`; changing `<X>` will cause `<repro>` to pass while `<invariant>` holds."*
   - If the fix fails to resolve the repro on the first attempt, revert the speculative edit and re-examine the evidence instead of stacking patches.
5. **Lock In With a Regression Test (Evidence Gate)**:
   - Keep the minimal reproduction as an automated regression test.
   - Run the regression test plus surrounding suites and cite **both** the failing-before and passing-after command outputs (plus an explicit scoping statement of what was/was not tested).

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "Let me try a quick fix first before writing a repro." | Unreproduced fixes guess at symptoms; capture a deterministic failing repro first. |
| "It passed on retry, so it's just flaky." | Intermittency signals race, state leak, or timing bugs; isolate state instead of ignoring it. |
| "My first patch didn't fix it, so I'll add another patch." | Revert failed speculative edits before testing a new hypothesis so you never stack noise. |

See structured triage tables and `git bisect` templates in [references/debugging-playbook.md](references/debugging-playbook.md).
