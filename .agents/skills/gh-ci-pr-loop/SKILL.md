---
name: gh-ci-pr-loop
description: Triages failing GitHub Actions CI runs via gh run view --log-failed, reproduces failures locally, applies minimal fixes, and reads or resolves pull request review threads via gh api. Don't use for creating new repositories, writing GitHub Actions YAML from scratch, or non-GitHub CI systems (GitLab, Buildkite, Jenkins).
---

# GitHub CI & PR Review Loop

Use this skill to close the loop on failing GitHub Actions checks and open pull request review comments using the GitHub CLI (`gh`) with compact, filtered log collection.

## Prerequisites

- Authenticated `gh` CLI (`gh auth status`) inside a GitHub repository.
- Confirm target PR number or workflow run ID before running mutating commands.

## 1. Collect CI Failure & PR Review Context (Read-Only)

Use the bundled read-only collector to avoid flooding context with full CI logs:

```bash
# Inspect a failing workflow run (last 120 failed log lines)
bash .agents/skills/gh-ci-pr-loop/scripts/collect_ci_failure.sh --run <run-id>

# Inspect PR checks and review comments
bash .agents/skills/gh-ci-pr-loop/scripts/collect_ci_failure.sh --pr <pr-number>

# Preview commands without calling GitHub
bash .agents/skills/gh-ci-pr-loop/scripts/collect_ci_failure.sh --pr 42 --dry-run
```

Run `--help` to see all options (`--run`, `--pr`, `--repo`, `--tail`, `--dry-run`).

## 2. Triage & Local Reproduction Loop

1. **Extract the exact failing step and command** from `gh run view <run-id> --log-failed`.
2. **Reproduce locally first** using the exact test, lint, or build command from the workflow job.
3. **Apply the minimal surgical fix** addressing the root cause (no unrelated refactors).
4. **Re-run the local check** and confirm exit code `0` before committing or pushing.

## 3. PR Review Comment Resolution

1. Fetch inline review comments and file/line anchors:
   ```bash
   gh api "repos/{owner}/{repo}/pulls/<pr-number>/comments" \
     --jq '.[] | {id, path, line, author: .user.login, body}'
   ```
2. For each actionable comment:
   - Inspect the referenced `path` and `line`.
   - Implement the requested change (or explain concisely why a different trade-off is safer).
   - Verify with local tests.
3. Only after user confirmation (or explicit instruction to reply/push), post concise replies referencing the fixing commit SHA:
   ```bash
   gh api -X POST "repos/{owner}/{repo}/pulls/<pr-number>/comments/<comment-id>/replies" \
     -f body="Fixed in <short-sha>: <1-sentence summary>."
   ```

## Guardrails

- Never rewrite remote branch history, merge PRs, or dismiss reviews unless the user explicitly asks.
- Never paste raw multi-thousand-line CI logs into chat; summarize to failing job, failing command, and root-cause `file:line`.
