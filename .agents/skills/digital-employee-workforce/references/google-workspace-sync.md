# Google Workspace & Live Google Drive Monitor Guide

Optional integrations for connecting a Digital Employee Workforce with **Gmail**, **Google Drive**, and **Google Calendar** while preserving strict human-approval boundaries.

## 1. Supported Connection Modes

| Tool | Recommended Connection | Default Digital Employee Scope | Human-Approval Gate |
| :--- | :--- | :--- | :--- |
| **Google Drive (Live Monitor)** | Google Drive for Desktop local sync folder (`--gdrive-dir`) **and/or** official Antigravity `gdrive` plugin | Auto-syncs `command_center.html`, `workforce.json`, `workforce_status.md`, and `sync_manifest.json` after **every** task status change | Automatic read/write strictly inside the designated `DigitalWorkforce` Drive folder |
| **Gmail** | Official Antigravity `gmail` plugin | Triage inbox, summarize customer/ops threads, and create **draft** replies | **Never send** external emails without explicit human approval |
| **Google Calendar** | Official Antigravity `gcalendar` plugin | Read daily schedule, surface milestone deadlines, and propose standup/review blocks | **Never send** external invites or modify others' calendars without approval |

## 2. Enabling Auto-Sync Google Drive Monitor

Point `--gdrive-dir` to your synced Google Drive folder (for example on macOS Google Drive for Desktop: `~/Library/CloudStorage/GoogleDrive-<account>/My Drive/DigitalWorkforce`, or any synced Drive folder on Windows/Linux):

```bash
python3 .agents/skills/digital-employee-workforce/scripts/workforce_ops.py connect-workspace /tmp/workforce.json \
  --gmail --gdrive --calendar \
  --gdrive-dir "/path/to/My Drive/DigitalWorkforce" \
  --gdrive-folder-url "https://drive.google.com/drive/folders/<folder-id>"
```

Once configured with `auto_sync_on_task_change: true` (the default):
- Every `add-task`, `update-task`, and `complete-task` command **automatically** updates four monitor files inside `--gdrive-dir`:
  1. `command_center.html` — zero-CDN interactive dashboard viewable from Google Drive or any browser.
  2. `workforce_status.md` — clean mobile-friendly Markdown snapshot of roster, open/done tasks, and last event.
  3. `workforce.json` — structured backup of company context, employees, tasks, and learnings.
  4. `sync_manifest.json` — UTC timestamp, trigger event, and task status counts.
- If using the official Antigravity **Google Drive** plugin instead of Google Drive for Desktop, upload or overwrite those same four files in the target Drive folder after each task status change.

## 3. Security & Privacy Guardrails

- Never store OAuth tokens, client secrets, or raw credentials inside `workforce.json` or `command_center.html`.
- Keep Gmail in **read + draft-only** mode for autonomous employees; require human confirmation before sending.
- Scope Google Drive writes strictly to a dedicated project folder rather than root Drive.
