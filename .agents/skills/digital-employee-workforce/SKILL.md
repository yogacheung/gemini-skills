---
name: digital-employee-workforce
description: Designs and operates a multi-agent Digital Employee Workforce for any business—interviewing the user for company info and daily operations, identifying missing context, right-sizing employee headcount and roles, tracking tasks in a zero-CDN interactive HTML Command Center, and turning completed task learnings into reusable position-specific Agent Skills. Don't use for single-file bug fixes (use gemini-strict-exec) or authoring standalone generic skills without a workforce model (use skill-author).
---

# Digital Employee Workforce Studio

Use this skill to design, right-size, onboard, and operate a team of **Digital Employees** tailored to any company's actual business operations—complete with guided discovery, human-approval gates, task-driven learning, position-skill promotion, and a zero-CDN interactive HTML Command Center.

## End-to-End Workforce Process

Consult [references/workforce-architecture.md](references/workforce-architecture.md) for headcount sizing, role templates, and operating cadence:

1. **Company & Operations Intake (Never Assume)**:
   - Ask the user for company offer, ICP, revenue model, 90-day North Star KPI, constraints/human-approval guardrails, recurring daily/weekly operations, top bottlenecks, and current tool stack.
   - Run `workforce_ops.py assess` to automatically spot missing context and surface targeted follow-up questions before locking roles.
2. **Right-Size Headcount & Positions**:
   - Recommend the leanest effective roster (e.g., 3 core positions for solo/early teams, 5+ for scaling ops) mapped directly to the user's real bottlenecks—never invent redundant roles.
   - Assign each digital employee a clear mission, daily duties, KPI ownership, least-privilege scope, and isolated `git worktree` / ops folder.
3. **Dispatch, Auto-Triage, Postpone & Autonomous Operation**:
   - New tasks default to **`open`** (Unassigned Pool); specialists auto-claim matching tasks or **`EMP-01` (Chief of Staff)** triages and assigns them to the best-fit owner.
   - Support full lifecycle states: `open` → `backlog` → `in_progress` → `review` (Chief of Staff auto-approves standard deliverables; high-risk legal/finance/deploy items escalate to Founder) → `done`, plus **`postponed`** (defer/snooze tasks not ready yet, with `Resume -> open`).
   - Run `workforce_ops.py auto-cycle` (or schedule a daily cron) so employees automatically claim open tasks, pick up backlog work, follow up, and communicate in the **Team Comms & Activity** feed.
4. **Learn From Tasks & Save Position Skills**:
   - When a digital employee completes a repeatable task, capture the concrete lesson, steps, and verification checks via `complete-task --lesson "..."`.
   - Graduate recurring learnings into a reusable `agentskills.io`-compliant **Position Skill** via `export-skill`, then validate with `skill-budget-auditor` and `skill-vetter`.
5. **Render Interactive HTML Command Center & Live Google Drive Monitor (`scripts/workforce_ops.py`)**:
   - Output a zero-CDN interactive dashboard to review company context, answer discovery gaps, hire/adjust employees, move Kanban tasks, log learnings, and export updated JSON or `ops/` Markdown reports.
   - **Optional Google Workspace Connectors** (see [references/google-workspace-sync.md](references/google-workspace-sync.md)): connect **Gmail** (triage & draft-only gate), **Google Calendar** (standup & milestone tracking), and a **Live Google Drive Monitor** (`connect-workspace --gdrive-dir <synced-drive-folder>`) that automatically updates `command_center.html`, `workforce_status.md`, `workforce.json`, and `sync_manifest.json` after **every** task status change (`add-task`, `update-task`, `complete-task`).

## Deterministic CLI Workflow

```bash
# 1. Initialize company workforce state JSON
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py init /tmp/workforce.json \
  --company "Northstar Ops" --industry "B2B SaaS" --stage early --kpi "Grow paid teams to 50"

# 2. Detect missing company info & recommend right-sized digital employee headcount
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py assess /tmp/workforce.json

# 3. Hire a position, assign a task, complete it with a lesson, and export a Position Skill
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py hire /tmp/workforce.json \
  --title "Growth & Research Ops" --department growth --duties "Weekly competitor diff, ICP outreach prep"
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py add-task /tmp/workforce.json \
  --owner OPEN --pillar "Operations" --priority P1 --title "Automate morning KPI pulse"
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py auto-cycle /tmp/workforce.json --json
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py update-task /tmp/workforce.json \
  --id T-01 --status postponed --postpone-reason "Deferred to next week"
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py complete-task /tmp/workforce.json \
  --id T-01 --outcome "Shipped daily pulse script" --lesson "Always compare week-over-week deltas before flagging anomalies"
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py export-skill /tmp/workforce.json \
  --employee EMP-01 --slug "chief-of-staff-daily-pulse" --out-dir /tmp/position-skills

# 4. Optional: connect Gmail, Google Calendar & auto-sync Live Google Drive Monitor
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py connect-workspace /tmp/workforce.json \
  --gmail --gdrive --calendar --gdrive-dir "/path/to/My Drive/DigitalWorkforce"
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py update-task /tmp/workforce.json \
  --id T-01 --status review --notes "Ready for founder sign-off"

# 5. Render zero-CDN interactive HTML Command Center locally
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py render /tmp/workforce.json \
  --output /tmp/workforce_command_center.html
```
