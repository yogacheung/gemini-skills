#!/usr/bin/env python3
"""Render project-state.json into a self-contained interactive HTML review report."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _badge(status: str) -> str:
    cls_map = {
        "PASSED": "ok",
        "CLOSED": "ok",
        "READY": "ok",
        "DELIVERED": "ok",
        "IN_PROGRESS": "info",
        "INTEGRATION": "info",
        "DISCOVERY": "info",
        "PENDING": "muted",
        "TODO": "muted",
        "FAILED": "bad",
        "BLOCKED": "bad",
        "OPEN": "warn",
        "CRITICAL": "bad",
        "HIGH": "warn",
        "MEDIUM": "info",
        "LOW": "muted",
    }
    cls = cls_map.get(status.upper(), "muted")
    return f'<span class="badge {cls}">{_esc(status)}</span>'


def render_html(data: dict[str, Any], req_text: str) -> str:
    proj = data.get("project", {})
    phases = data.get("phases", [])
    tasks = data.get("tasks", [])
    tickets = data.get("tickets", [])

    passed_tasks = sum(1 for t in tasks if t.get("status") == "PASSED")
    open_tickets = sum(1 for k in tickets if k.get("status") != "CLOSED")
    proj_name = proj.get("name", "Untitled Project")

    phase_cards = []
    for ph in phases:
        res_html = "".join(f"<li>{_esc(r)}</li>" for r in ph.get("resources", [])) or "<li>None specified</li>"
        phase_cards.append(
            f"""<div class="card">
  <div class="card-head"><strong>{_esc(ph.get('id'))}: {_esc(ph.get('name'))}</strong> {_badge(ph.get('status', 'PENDING'))}</div>
  <p>{_esc(ph.get('goal'))}</p>
  <details><summary>Required Resources</summary><ul>{res_html}</ul></details>
  <div class="fb-box" data-section="Phase {_esc(ph.get('id'))}: {_esc(ph.get('name'))}"></div>
</div>"""
        )

    task_rows = []
    for t in tasks:
        res_list = ", ".join(t.get("resources", [])) or "—"
        deps_list = ", ".join(t.get("depends_on", [])) or "None"
        worker_label = t.get("worker") or "Unassigned"
        task_rows.append(
            f"""<details class="card task-card" open>
  <summary class="card-head">
    <span><strong>{_esc(t.get('id'))}</strong> · {_esc(t.get('title'))} <span class="muted">({_esc(t.get('phase_id'))} · {_esc(t.get('role'))} · {_esc(worker_label)})</span></span>
    {_badge(t.get('status', 'TODO'))}
  </summary>
  <div class="meta-grid">
    <div><span class="label">Skill (Hat):</span> <code>{_esc(t.get('skill'))}</code></div>
    <div><span class="label">Worker:</span> <code>{_esc(worker_label)}</code></div>
    <div><span class="label">Depends On:</span> <code>{_esc(deps_list)}</code></div>
    <div><span class="label">Resources:</span> {_esc(res_list)}</div>
    <div><span class="label">Test Cmd:</span> <code>{_esc(t.get('test_cmd') or '—')}</code></div>
    <div><span class="label">Doc Path:</span> <code>{_esc(t.get('doc_path') or '—')}</code></div>
  </div>
  <p><span class="label">Test Evidence:</span> {_esc(t.get('test_evidence') or 'Pending verification')}</p>
  <p><span class="label">Task Notes:</span> {_esc(t.get('notes') or '—')}</p>
  <div class="fb-box" data-section="Task {_esc(t.get('id'))}: {_esc(t.get('title'))}"></div>
</details>"""
        )

    ticket_rows = []
    for k in tickets:
        ticket_rows.append(
            f"""<div class="card ticket-card" data-status="{_esc(k.get('status', 'OPEN'))}">
  <div class="card-head">
    <span><strong>{_esc(k.get('id'))}</strong> · {_esc(k.get('title'))}</span>
    <span>{_badge(k.get('severity', 'MEDIUM'))} {_badge(k.get('status', 'OPEN'))}</span>
  </div>
  <div class="meta-grid">
    <div><span class="label">Assigned Phase:</span> <strong>{_esc(k.get('assigned_phase'))}</strong></div>
    <div><span class="label">Related Task:</span> <code>{_esc(k.get('task_id') or '—')}</code></div>
  </div>
  <p><span class="label">Repro:</span> {_esc(k.get('repro') or '—')}</p>
  <p><span class="label">Resolution:</span> {_esc(k.get('resolution') or 'Pending fix')}</p>
  <div class="fb-box" data-section="Ticket {_esc(k.get('id'))}: {_esc(k.get('title'))}"></div>
</div>"""
        )

    req_block = (
        f"<pre class='req-pre'>{_esc(req_text)}</pre>"
        if req_text.strip()
        else f"<p>{_esc(proj.get('summary') or 'No requirements document attached yet.')}</p>"
    )

    storage_key = f"gemini_project_feedback::{proj_name}"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(proj_name)} — Project Delivery Report</title>
<style>
  :root {{ --bg:#f7f8fa; --card:#ffffff; --ink:#161b22; --muted:#57606a; --line:#d0d7de; --accent:#0969da; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.5; }}
  header {{ background:#0d1117; color:#f0f6fc; padding:24px 32px; border-bottom:1px solid #30363d; }}
  header h1 {{ margin:0 0 6px; font-size:1.5rem; }}
  .stats {{ display:flex; flex-wrap:wrap; gap:12px; margin-top:14px; }}
  .stat {{ background:#161b22; border:1px solid #30363d; border-radius:8px; padding:8px 14px; font-size:0.9rem; }}
  main {{ max-width:1040px; margin:24px auto 64px; padding:0 20px; }}
  section {{ margin-bottom:28px; }}
  h2 {{ font-size:1.15rem; border-bottom:1px solid var(--line); padding-bottom:6px; margin-bottom:14px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin-bottom:12px; }}
  .card-head {{ display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; }}
  .meta-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:8px; margin:10px 0; font-size:0.9rem; }}
  .label {{ color:var(--muted); font-weight:600; }}
  .muted {{ color:var(--muted); font-size:0.9rem; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.75rem; font-weight:600; }}
  .badge.ok {{ background:#dafbe1; color:#116329; }}
  .badge.info {{ background:#ddf4ff; color:#0969da; }}
  .badge.warn {{ background:#fff8c5; color:#9a6700; }}
  .badge.bad {{ background:#ffebe9; color:#cf222e; }}
  .badge.muted {{ background:#eaeef2; color:#57606a; }}
  .req-pre {{ background:#f6f8fa; border:1px solid var(--line); border-radius:8px; padding:12px; white-space:pre-wrap; font-size:0.88rem; }}
  .fb-box {{ margin-top:10px; padding-top:10px; border-top:1px dashed var(--line); }}
  .fb-box textarea {{ width:100%; min-height:56px; padding:8px; border:1px solid var(--line); border-radius:6px; font:inherit; font-size:0.88rem; }}
  .toolbar {{ display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin-bottom:16px; }}
  button {{ cursor:pointer; border:1px solid var(--line); background:#fff; padding:6px 12px; border-radius:6px; font:inherit; font-size:0.85rem; }}
  button.primary {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  code {{ background:#eff1f3; padding:1px 5px; border-radius:4px; font-size:0.85em; }}
</style>
</head>
<body>
<header>
  <h1>{_esc(proj_name)} {_badge(proj.get('status', 'DISCOVERY'))}</h1>
  <div class="muted" style="color:#8b949e;">{_esc(proj.get('summary'))}</div>
  <div class="stats">
    <div class="stat">Phases: <strong>{len(phases)}</strong></div>
    <div class="stat">Tasks Passed: <strong>{passed_tasks}/{len(tasks)}</strong></div>
    <div class="stat">Open Tickets: <strong>{open_tickets}/{len(tickets)}</strong></div>
    <div class="stat">Updated: <strong>{_esc(proj.get('updated_at', ''))}</strong></div>
  </div>
</header>
<main>
  <div class="toolbar">
    <button class="primary" onclick="exportFeedback('md')">Export Feedback (Markdown)</button>
    <button onclick="exportFeedback('json')">Export Feedback (JSON)</button>
    <span id="save-note" class="muted">Comments auto-save in your browser.</span>
  </div>

  <section>
    <h2>Step 1 · Requirements & Scope</h2>
    <div class="card">
      <div class="muted">Source: <code>{_esc(proj.get('requirements_doc', 'docs/REQUIREMENTS.md'))}</code></div>
      {req_block}
      <div class="fb-box" data-section="Step 1: Requirements"></div>
    </div>
  </section>

  <section>
    <h2>Steps 2–3 · Phases & Resource Allocation</h2>
    {''.join(phase_cards) or '<div class="card muted">No phases added yet.</div>'}
  </section>

  <section>
    <h2>Steps 4 & 6 · Task Execution, Test Evidence & Documentation</h2>
    {''.join(task_rows) or '<div class="card muted">No tasks added yet.</div>'}
  </section>

  <section>
    <h2>Step 5 · Issue Tickets & Phase Triage</h2>
    <div class="toolbar">
      <button onclick="filterTickets('ALL')">All</button>
      <button onclick="filterTickets('OPEN')">Open</button>
      <button onclick="filterTickets('CLOSED')">Closed</button>
    </div>
    {''.join(ticket_rows) or '<div class="card muted">No issue tickets logged.</div>'}
  </section>

  <section>
    <h2>Steps 7–8 · Merge & Delivery Sign-Off</h2>
    <div class="card">
      <p><span class="label">Overall Status:</span> {_badge(proj.get('status', 'DISCOVERY'))}</p>
      <p><span class="label">Delivery Gate:</span> {"Ready for delivery (all tasks passed, 0 open tickets)." if passed_tasks == len(tasks) and tasks and open_tickets == 0 else "In progress — resolve remaining tasks or open tickets before final delivery."}</p>
      <div class="fb-box" data-section="Steps 7-8: Delivery Sign-Off"></div>
    </div>
  </section>
</main>
<script>
const STORAGE_KEY = {json.dumps(storage_key)};
const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{{}}");

document.querySelectorAll('.fb-box').forEach((box) => {{
  const key = box.dataset.section;
  const label = document.createElement('label');
  label.className = 'muted';
  label.textContent = 'Review Comment / Feedback:';
  const ta = document.createElement('textarea');
  ta.placeholder = 'Add feedback or change requests for ' + key + '...';
  ta.value = saved[key] || '';
  ta.addEventListener('input', () => {{
    saved[key] = ta.value;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(saved));
    document.getElementById('save-note').textContent = 'Saved locally at ' + new Date().toLocaleTimeString();
  }});
  box.appendChild(label);
  box.appendChild(ta);
}});

function filterTickets(status) {{
  document.querySelectorAll('.ticket-card').forEach((el) => {{
    el.style.display = (status === 'ALL' || el.dataset.status === status) ? '' : 'none';
  }});
}}

function exportFeedback(fmt) {{
  const entries = Object.entries(saved).filter(([, v]) => v && v.trim());
  const content = fmt === 'json'
    ? JSON.stringify({{ project: {json.dumps(proj_name)}, feedback: Object.fromEntries(entries) }}, null, 2)
    : '# Feedback for ' + {json.dumps(proj_name)} + '\\n\\n' + (entries.length ? entries.map(([k, v]) => '## ' + k + '\\n' + v.trim()).join('\\n\\n') : 'No comments recorded.');
  const blob = new Blob([content], {{ type: fmt === 'json' ? 'application/json' : 'text/markdown' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = fmt === 'json' ? 'feedback.json' : 'feedback.md';
  a.click();
}}
</script>
</body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render project-state.json into an interactive HTML delivery report with feedback export."
    )
    parser.add_argument(
        "state",
        nargs="?",
        default="project-state.json",
        help="Path to project-state.json (default: project-state.json).",
    )
    parser.add_argument(
        "--output",
        default="project-report.html",
        help="Output HTML file path (default: project-report.html).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    state_path = Path(args.state)
    if not state_path.is_file():
        print(f"ERROR: State file not found: {state_path}", file=sys.stderr)
        return 1

    data = json.loads(state_path.read_text(encoding="utf-8"))
    req_path = Path(data.get("project", {}).get("requirements_doc", ""))
    req_text = ""
    if req_path.is_file():
        req_text = req_path.read_text(encoding="utf-8")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(data, req_text), encoding="utf-8")
    print(f"Generated interactive report: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
