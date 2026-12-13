---
name: project-kickoff-orchestrator
description: Orchestrates an end-to-end 9-step software project lifecycle using a lean worker pool that dynamically switches skills to eliminate idle time—covering guided requirements, UX/architecture planning, phase/resource allocation, test-gated tasks, issue ticketing, task docs, merge QA, delivery, and an interactive HTML review report. Don't use for single-file bug fixes (use gemini-strict-exec or systematic-debugging) or standalone code security scans (use code-security-reviewer).
---

# Project Kickoff & Delivery Orchestrator

Runs new projects from idea to verified delivery using a state-tracked 9-step pipeline (`project-state.json`) and a **minimum-worker, skill-switching pool** so no agent sits idle waiting on role handoffs.

## Operating Principle: Minimum Workers, Dynamic Skill-Switching

- **Minimum Headcount**: Default to **1 worker** for sequential work or **2 workers** (cap at 3) only when `dispatch` shows independent unblocked tasks (`git-worktree-flow` / `/swarm`).
- **Switch Hats via Skills**: Never lock an employee/agent to a single static role. When a worker finishes a task, run `dispatch` to pull the next unblocked task and load its target `SKILL.md` (switching between PM, UX, SWE, QA, and Writer seamlessly).

## 9-Step Lifecycle

1. **Requirements Discovery (PM/BA Hat)**:
   - If the user is unsure, run a bounded discovery interview, lock `docs/REQUIREMENTS.md` (`doc-coauthoring-flow`), and initialize tracking:
     ```bash
     python3 .agents/skills/project-kickoff-orchestrator/scripts/project_tracker.py init "Project Name" --summary "Goal" --max-workers 2
     ```
2. **Architecture, UX & Task Planning (UX + SWE Hats)**:
   - Define `DESIGN.md` (`craft-web-design`), system layout, and vertical tracer-bullet tasks (`enterprise-frontend-architect`, `enterprise-backend-api`, `enterprise-db-architect`).
3. **Allocate Phases, Dependencies & Resources**:
   - Register phases (`add-phase`) and tasks (`add-task --depends-on ...`) with skill targets and acceptance test commands.
4. **Pull-Based, Test-Gated Execution**:
   - Workers pull the next unblocked task (`dispatch --worker worker-1`), switch to its listed skill, execute in an isolated worktree (`gemini-strict-exec`), and advance **only** after `pass-task` records passing test output.
5. **Issue Ticketing & Phase Triage (QA + SWE Hats)**:
   - On failure, run `fail-task` and `create-ticket` assigned to the owning phase; diagnose (`systematic-debugging`), fix, re-test, and `close-ticket`.
6. **Per-Task Documentation (Writer Hat)**:
   - Record decisions, changed files, test output, and caveats in `docs/tasks/<TASK-ID>.md` (`de-ai-technical-writer`).
7. **Merge & Integration Regression**:
   - Merge task branches (`git-worktree-flow`), run integration tests plus `code-security-reviewer`, `ui-accessibility-audit`, `playwright-local-verify`, and `gh-ci-pr-loop`.
8. **Delivery Readiness Gate**:
   - Confirm all tasks `PASSED`, 0 open tickets, updated runbooks, and run `set-project-status READY` (`agent-handoff`).
9. **Interactive HTML Project Report**:
   - Render self-contained `project-report.html` with collapsible docs, ticket filters, and exportable user feedback:
     ```bash
     python3 .agents/skills/project-kickoff-orchestrator/scripts/render_project_report.py project-state.json --output project-report.html
     ```

## References & Resources

- Lean staffing, skill-switching & routing matrix: [references/roles-and-gates.md](references/roles-and-gates.md)
- State schema: [resources/PROJECT_STATE_SCHEMA.json](resources/PROJECT_STATE_SCHEMA.json)
