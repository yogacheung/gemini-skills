---
name: playwright-local-verify
description: Verifies local web apps in headless Chromium across desktop (1440x900) and mobile (375x812) viewports, supports Vercel agent-browser accessibility-tree (@e1) snapshots for low-token interaction, and runs deterministic A/B comparison gates (ab_verify.py) before confirming tasks complete. Don't use for scraping external sites, bypassing CAPTCHAs, or general exploratory browsing (use /browser).
---

# Playwright Local Page Verification

Use this skill to run repeatable, headless Chromium checks against a locally running web server (`localhost` / `127.0.0.1`) for visual regression, responsive layout checks, and zero-console-error verification.

## Prerequisites

- Local web server running (e.g., `npm run dev`, `vite`, or `python3 -m http.server 8000`).
- Python Playwright + Chromium installed in your active environment (or run via `uv run --with playwright`).

## Running Verification

Verify desktop (`1440x900`) and save a screenshot:

```bash
python3 .agents/skills/playwright-local-verify/scripts/verify_page.py \
  --url http://127.0.0.1:8000 \
  --viewport 1440x900 \
  --screenshot /tmp/desktop.png
```

Verify mobile (`375x812`) with JSON output:

```bash
python3 .agents/skills/playwright-local-verify/scripts/verify_page.py \
  --url http://127.0.0.1:8000 \
  --viewport 375x812 \
  --screenshot /tmp/mobile.png \
  --json
```

Run `--help` to view all options (`--url`, `--viewport`, `--screenshot`, `--wait-until`, `--timeout`, `--json`, `--allow-remote`).

## Standard Verification Workflow

1. **Start or confirm local server** on `127.0.0.1` / `localhost`.
2. **Run desktop (`1440x900`) and mobile (`375x812`) checks** with `--screenshot` written to `/tmp/` (never commit temporary screenshots to the repo).
3. **Inspect results**:
   - Confirm HTTP status `< 400`.
   - Confirm `0` browser `console.error` messages and `0` uncaught `pageerror` exceptions.
   - Inspect the generated PNG screenshots for layout overflow, clipping, or broken styles.
4. **Clean up**: Stop any temporary test server and remove temporary screenshots when finished.

## Low-Token Interactive Flows (`agent-browser` Accessibility Snapshots)

When `agent-browser` (Vercel Labs CLI) is installed on `PATH`, prefer its accessibility-tree snapshot loop over dumping raw HTML (~90% fewer tokens):

```bash
agent-browser open http://127.0.0.1:8000
agent-browser snapshot -i          # Lists interactive elements with short @e1, @e2 refs
agent-browser click @e1            # Act by semantic ref (survives CSS refactors)
agent-browser snapshot -i          # Confirm updated UI state
agent-browser close
```

## A/B Verification Gate (Before Confirming Tasks Completed)

Compare **Variant A (Baseline)** vs. **Variant B (Candidate)** across desktop + mobile viewports to catch console errors, uncaught exceptions, horizontal overflow, or ARIA regressions before declaring a UI task done:

```bash
python3 .agents/skills/playwright-local-verify/scripts/ab_verify.py \
  --url-a http://127.0.0.1:8000 \
  --url-b http://127.0.0.1:8001 \
  --out-dir /tmp/ab_verify \
  --fail-on-b-regression \
  --json
```

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "The CSS diff looks clean—skip mobile `375x812` and A/B verification." | Mobile overflow and console errors routinely hide behind clean diffs; run `ab_verify.py` across desktop + mobile before confirming done. |
| "Dump the full DOM HTML to find a button selector." | Raw HTML wastes thousands of tokens; use `agent-browser snapshot -i` (`@eN` refs) or semantic ARIA queries. |

## Guardrails

- Restricts targets to `localhost`, `127.0.0.1`, or `::1` by default to prevent accidental external requests (requires explicit `--allow-remote` override).
- Never store generated screenshots inside the repository working tree unless the user explicitly asks to update snapshot baselines.
