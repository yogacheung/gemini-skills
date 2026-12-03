---
name: playwright-local-verify
description: Verifies local web applications in headless Playwright Chromium across desktop (1440x900) and mobile (375x812) viewports, capturing console errors, uncaught page exceptions, HTTP status, and full-page screenshots via a deterministic Python script. Don't use for scraping external websites, bypassing authentication/CAPTCHAs, or interactive exploratory browsing (use /browser instead).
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

## Guardrails

- Restricts targets to `localhost`, `127.0.0.1`, or `::1` by default to prevent accidental external requests (requires explicit `--allow-remote` override).
- Never store generated screenshots inside the repository working tree unless the user explicitly asks to update snapshot baselines.
