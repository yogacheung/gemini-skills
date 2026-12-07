# Role Playbooks, Quality Gates & Skill Routing

## Role Responsibilities

| Role | Primary Steps | Key Responsibilities | Quality Gate |
| :--- | :--- | :--- | :--- |
| **Project Manager (PM)** | 1, 3, 8, 9 | Guided discovery interview, MVP scoping, phase/resource allocation, release sign-off, stakeholder HTML report. | Requirements signed off; 0 open blocker tickets at delivery. |
| **UX Designer** | 1, 2, 7, 9 | User flows, `DESIGN.md` tokens, typography/layout direction, WCAG 2.1 AA review, readable HTML report UX. | `ui-accessibility-audit` & `craft-web-design` slop check pass. |
| **Senior Software Engineer** | 2, 4, 5, 6, 7 | System architecture, DB/API contracts, TDD implementation, root-cause fixes, per-task docs, branch merges. | Task acceptance tests & `code-security-reviewer` pass. |
| **QA / Release** | 4, 5, 7, 8 | Test execution, ticket creation & phase triage, browser/E2E verification, integration regression. | Every task has recorded test output; all tickets closed. |

## Guided Discovery Questions (When User Is Unsure)

Ask 2–4 concise, bounded questions at a time rather than dumping a 20-question form:
1. **Outcome & Users**: Who will use this, and what single problem must it solve on day one?
2. **Surface & Stack**: Web app, API/CLI, mobile, or full-stack (and any required language/cloud)?
3. **Must-Have vs. Later**: Which 2–3 features define a usable v1 vs. nice-to-have v2?
4. **Constraints**: Deadlines, hosting budget, auth/compliance, or existing repos/data?

## Specialist Skill Routing Matrix

| Lifecycle Need | Invoke Skill |
| :--- | :--- |
| Collaborative spec drafting | `doc-coauthoring-flow` |
| Bespoke UI/UX & `DESIGN.md` | `craft-web-design` |
| Next.js / frontend architecture | `enterprise-frontend-architect` |
| Backend API, auth, OTel, Docker | `enterprise-backend-api` |
| PostgreSQL / Prisma / migrations | `enterprise-db-architect` |
| Surgical TDD coding | `gemini-strict-exec` |
| Parallel branch isolation | `git-worktree-flow` |
| Root-cause bug triage | `systematic-debugging` |
| Pre-merge AppSec scan | `code-security-reviewer` |
| WCAG & React perf audit | `ui-accessibility-audit` |
| Headless browser E2E check | `playwright-local-verify` |
| GitHub Actions & PR loop | `gh-ci-pr-loop` |
| Task & release docs cleanup | `de-ai-technical-writer` |
| Cross-session handoff | `agent-handoff` |
