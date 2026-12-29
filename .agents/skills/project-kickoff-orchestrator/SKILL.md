---
name: project-kickoff-orchestrator
description: Orchestrates a 9-step software project lifecycle (Define -> Plan -> Build -> Verify -> Review -> Ship) using a lean skill-switching worker pool, test-gated tasks, issue tickets, and an interactive HTML review report. Don't use for single-file fixes (use gemini-strict-exec) or standalone security scans (use code-security-reviewer).
---

# Project Kickoff & Delivery Orchestrator

Runs new projects from idea to verified delivery using a state-tracked 9-step pipeline (`project-state.json`) and a **minimum-worker, skill-switching pool** so no agent sits idle waiting on role handoffs.

## Operating Principle: Minimum Workers, Dynamic Skill-Switching

- **Minimum Headcount**: Default to **1 worker** for sequential work or **2 workers** (cap at 3) only when `dispatch` shows independent unblocked tasks (`git-worktree-flow` / `/swarm`).
- **Switch Hats via Skills**: Never lock an employee/agent to a single static role. When a worker finishes a task, run `dispatch` to pull the next unblocked task and load its target `SKILL.md` (switching between PM, UX, SWE, QA, and Writer seamlessly).

## 9-Step Lifecycle (`Define -> Plan -> Build -> Verify -> Review -> Ship`)

1. **Define — Requirements Discovery (PM/BA Hat)**:
   - If requirements have open trade-offs, run a stateless frontier-round interview (`grill-me` `❓`/`➡️` protocol), lock `docs/REQUIREMENTS.md` (`doc-coauthoring-flow`), and initialize tracking:
     ```bash
     python3 .agents/skills/project-kickoff-orchestrator/scripts/project_tracker.py init "Project Name" --summary "Goal" --max-workers 2
     ```
2. **Plan — Architecture, UX & Atomic Task Slices (UX + SWE Hats)**:
   - Define `DESIGN.md` (`craft-web-design`), system layout, and thin vertical tracer-bullet slices sized for a single context window (`enterprise-frontend-architect`, `enterprise-backend-api`, `enterprise-db-architect`).
   - On brownfield/existing repos (`>= 15` files), run `codebase-graphify` (`build`) first to inspect `GRAPH_REPORT.md` (god nodes, clusters, bridge nodes) before slicing tasks.
3. **Plan — Allocate Phases, Dependencies & Resources**:
   - Register phases (`add-phase`) and tasks (`add-task --depends-on ...`) with skill targets and concrete acceptance test commands.
4. **Build & Verify — Pull-Based, Test-Gated Execution**:
   - Workers pull the next unblocked task (`dispatch --worker worker-1`), switch to its listed skill, execute one thin slice in an isolated worktree (`gemini-strict-exec`), and advance **only** after `pass-task` records concrete passing test output.
5. **Verify — Issue Ticketing & Phase Triage (QA + SWE Hats)**:
   - On failure, run `fail-task` and `create-ticket` assigned to the owning phase; diagnose (`systematic-debugging`), fix, re-test, and `close-ticket`.
6. **Review — Per-Task Documentation (Writer Hat)**:
   - Record decisions, changed files, exact test outputs, and caveats in `docs/tasks/<TASK-ID>.md` (`prose-humanizer-scrubber`, Mode B Technical Docs).
7. **Review — Merge, Simplification & Multi-Axis QA**:
   - Merge task branches (`git-worktree-flow`), simplify over-complex diffs, and run integration tests plus `code-security-reviewer`, `ui-accessibility-audit`, `playwright-local-verify`, and `gh-ci-pr-loop`.
8. **Ship — Delivery Readiness Gate**:
   - Confirm all tasks `PASSED` with recorded proof, `0` open tickets, updated runbooks, and run `set-project-status READY` (`agent-handoff`).
9. **Ship — Interactive HTML Project Report**:
   - Render self-contained `project-report.html` with collapsible docs, ticket filters, and exportable user feedback:
     ```bash
     python3 .agents/skills/project-kickoff-orchestrator/scripts/render_project_report.py project-state.json --output project-report.html
     ```

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "Requirements are clear enough—skip the spec and start coding." | Ambiguous scope causes rework; lock `docs/REQUIREMENTS.md` and acceptance criteria first. |
| "Implement the whole phase in one big batch to go faster." | Monolithic diffs hide regressions; ship thin, test-gated vertical slices one at a time. |
| "Mark the task PASSED; I'll run tests during final QA." | Every task requires concrete passing test output in `pass-task` before advancing. |

## References & Resources

- Lean staffing, skill-switching & routing matrix: [references/roles-and-gates.md](references/roles-and-gates.md)
- State schema: [resources/PROJECT_STATE_SCHEMA.json](resources/PROJECT_STATE_SCHEMA.json)
