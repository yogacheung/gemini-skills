---
name: project-kickoff-orchestrator
description: Orchestrates an end-to-end 9-step software project lifecycle—guided requirements discovery, UX/architecture planning, phase/resource allocation, test-gated task execution, issue ticketing, per-task docs, merge/integration QA, delivery readiness, and an interactive HTML review report. Don't use for single-file bug fixes (use gemini-strict-exec or systematic-debugging) or standalone code security scans (use code-security-reviewer).
---

# Project Kickoff & Delivery Orchestrator

Runs new projects from ambiguous idea to verified delivery using a state-tracked 9-step pipeline (`project-state.json`) and specialist role routing.

## 9-Step Lifecycle

1. **Requirements Discovery (PM + BA)**:
   - If the user is unsure what they need, run a structured discovery interview (goals, target users, MVP scope, constraints, non-goals) using bounded questions.
   - Lock agreed requirements in `docs/REQUIREMENTS.md` (pair with `doc-coauthoring-flow` for large specs) and initialize tracking:
     ```bash
     python3 .agents/skills/project-kickoff-orchestrator/scripts/project_tracker.py init "Project Name" --summary "Goal"
     ```
2. **Architecture, UX & Task Planning (UX Designer + Senior SWE)**:
   - Define system structure, `DESIGN.md` / UX flows (`craft-web-design`), and stack blueprints (`enterprise-frontend-architect`, `enterprise-backend-api`, `enterprise-db-architect`).
3. **Allocate Tasks & Resources to Phases (PM)**:
   - Break work into ordered phases (`add-phase`) and tasks (`add-task`) with owner role, linked skill, inputs/outputs, and acceptance test command.
4. **Test-Gated Sequential Execution (Senior SWE + QA)**:
   - Execute one task at a time in an isolated branch/worktree (`git-worktree-flow` + `gemini-strict-exec`).
   - Run the task's acceptance test (`playwright-local-verify`, `pytest`, `vitest`). Advance **only** after `pass-task` records passing evidence.
5. **Issue Ticketing & Phase Triage (QA + Senior SWE)**:
   - If a test fails or a defect surfaces, run `fail-task` and open a ticket (`create-ticket`) assigned to the responsible phase; diagnose via `systematic-debugging`, fix, re-test, and `close-ticket`.
6. **Per-Task Documentation (Senior SWE + Writer)**:
   - Record design decisions, changed files, test commands, and caveats in `docs/tasks/<TASK-ID>.md` and `project-state.json` (polish via `de-ai-technical-writer`).
7. **Merge & Integration Regression (Senior SWE + AppSec)**:
   - Merge completed task branches (`git-worktree-flow`), run full integration tests plus `code-security-reviewer`, `ui-accessibility-audit`, and `gh-ci-pr-loop`, and verify zero open tickets.
8. **Delivery Readiness Gate (PM + Release Lead)**:
   - Confirm all phases passed, zero blocker tickets remain, `README.md`/runbooks are current, and capture release notes (`agent-handoff`).
9. **Interactive HTML Project Report (PM + UX)**:
   - Generate a self-contained, zero-CDN `project-report.html` recording Steps 1–8 with per-section comment boxes and JSON/Markdown feedback export:
     ```bash
     python3 .agents/skills/project-kickoff-orchestrator/scripts/render_project_report.py project-state.json --output project-report.html
     ```

## References & Resources

- Role playbooks, quality gates & skill-routing table: [references/roles-and-gates.md](references/roles-and-gates.md)
- State schema: [resources/PROJECT_STATE_SCHEMA.json](resources/PROJECT_STATE_SCHEMA.json)
