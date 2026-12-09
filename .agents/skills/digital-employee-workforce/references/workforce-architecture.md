# Digital Employee Workforce Architecture & Sizing Guide

Use this reference to right-size digital employee rosters, structure workspace operations, and graduate task learnings into reusable position skills.

## 1. Headcount & Role Sizing Matrix

Start lean and add positions only when recurring operations exceed one role's clean responsibility boundary:

| Company Stage / Workload | Recommended Headcount | Core Digital Employee Positions |
| :--- | :---: | :--- |
| **Solo Founder / Pre-Launch** | **3** | 1. Chief of Staff (Intake, Planning, KPI Pulse) · 2. Builder / Delivery Specialist · 3. QA & Risk Verifier |
| **Early Traction / Small Team** | **5** | + 4. Growth & Market Research Ops · 5. Customer Support & Docs Specialist |
| **Scaling / Multi-Function Ops** | **6–8** | + 6. Security & Compliance Auditor · 7. Finance & RevOps Analyst · 8. Content & Release Comms |

## 2. Guided Discovery Checklist (Ask When Missing)

If the user has not yet provided any item below, ask concise follow-up questions before finalizing the roster:
1. **Offer & ICP**: What product or service do you deliver, and who is the exact buyer/user?
2. **Revenue Model & 90-Day North Star KPI**: One measurable target that prioritizes every auto-generated task.
3. **Recurring Daily / Weekly Operations**: Morning, afternoon, and weekly duties that consume >30 min or frequently slip.
4. **Top Bottlenecks & Tool Stack**: Current repos, CRM, docs, ticketing, analytics, and communication channels.
5. **Human-Approval Guardrails**: Actions that must always pause at the `review` gate (production deploys, billing/pricing changes, external customer emails, public posts).

## 3. Workspace & Isolation Layout

```text
ops-workspace/
├── ops/
│   ├── company-profile.md     # Company context, ICP, KPI, constraints
│   ├── workforce.json         # Single source of truth for roles, tasks & learnings
│   ├── command-center.html    # Interactive zero-CDN HTML Command Center
│   └── reviews/               # Deliverables awaiting human approval
└── position-skills/           # Graduated, vetted SKILL.md bundles per position
    └── <position>-<workflow>/SKILL.md
```

For engineering-heavy teams, isolate concurrent code-modifying employees into sibling `git worktree` checkouts (pair with `git-worktree-flow`) so parallel tasks never collide.

## 4. Task-to-Position-Skill Graduation Rubric

Promote a digital employee's recorded task learnings into a saved **Position Skill** (`workforce_ops.py export-skill`) when:
- The task pattern recurs at least weekly (or across multiple clients/releases).
- At least 1–2 concrete lessons, edge cases, or verification checks were captured from real execution.
- Inputs, outputs, and human-approval boundaries are clear and deterministic.
- Always audit exported position skills with `skill-budget-auditor` and `skill-vetter` before activating them globally.
