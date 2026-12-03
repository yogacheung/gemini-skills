---
name: git-worktree-flow
description: Manages isolated git worktree workflows for parallel feature or bug-fix branches, including clean test-baseline checks, atomic conventional commits, and safe non-destructive worktree and branch cleanup. Don't use for triaging GitHub Actions CI logs or PR comments (use gh-ci-pr-loop instead).
---

# Git Worktree Flow

Use this skill to develop features, bug fixes, or experiments in an isolated `git worktree` so the primary checkout stays clean and parallel branches never clobber uncommitted state.

## 1. Create an Isolated Worktree

1. Inspect existing worktrees and current base branch first:
   ```bash
   git worktree list
   git status --short
   ```
2. Create a sibling worktree directory outside the main checkout (never inside the tracked repo tree):
   ```bash
   git worktree add -b feat/<short-slug> ../<repo>-<short-slug> main
   ```
3. Enter the new worktree and verify a **clean test baseline** before editing any code so pre-existing failures are separated from your changes.

## 2. Work With Atomic Conventional Commits

- Keep each worktree focused on a single cohesive task.
- Review `git status --short` and `git diff --stat` before staging.
- Use Conventional Commits (`feat(scope): ...`, `fix(scope): ...`, `docs(scope): ...`, `test(scope): ...`, `refactor(scope): ...`).
- Never mix unrelated formatting changes or scratch files into feature commits.

## 3. Safe, Non-Destructive Cleanup

Only remove a worktree after its branch is merged (or explicitly abandoned by the user) and `git status --short` inside that worktree is empty:

```bash
# 1. Confirm no uncommitted changes remain in the worktree
git -C ../<repo>-<short-slug> status --short

# 2. Remove clean worktree (non-destructive; refuses if dirty)
git worktree remove ../<repo>-<short-slug>

# 3. Delete merged local branch safely (refuses if unmerged)
git branch -d feat/<short-slug>

# 4. Prune stale worktree metadata
git worktree prune
```

## Safety Guardrails

- Always use non-destructive defaults (`git worktree remove`, `git branch -d`); never force-remove dirty worktrees or delete unmerged branches without explicit user approval.
- Never run `git worktree add` inside a subdirectory of the repository itself (which pollutes `git status` and risks accidental commits).
- Never rewrite shared remote history or push unless explicitly requested by the user.
