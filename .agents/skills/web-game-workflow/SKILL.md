---
name: web-game-workflow
description: Standardizes the end-to-end engineering workflow for any HTML5 web game—brief locking, local asset caching, Canvas/HUD architecture, input hygiene, and automated Playwright/Chrome testing—without assuming game genre, visual style, or characters. Don't use for shooter-specific combat/VFX mechanics (use arena-shooter-craft) or Game Design Bible planning alone (use game-design-studio).
---

# Web Game Engineering Workflow

Standardizes building, debugging, and verifying responsive 60 FPS HTML5 web games across any genre, art style, or character set chosen by the user.

## Workflow

1. **Lock User-Driven Brief**:
   - Take **game type/genre**, **visual style**, and **characters/theme** from the user's request; never hardcode defaults from prior projects.
   - For multi-phase builds, pair with `game-design-studio` to maintain a structured Game Design Bible and task tracker.

2. **Fetch & Cache Real Assets Locally**:
   - When real external sprites, artwork, audio, or metadata are requested, write a deterministic downloader in `scripts/` to store files locally under `assets/` and normalized JSON under `data/` so gameplay has zero runtime CORS or network flakiness.
   - Add an inline SVG `<link rel="icon">` in `index.html` to prevent `/favicon.ico` 404 console errors.

3. **Enforce Engine, HUD & Input Hygiene**:
   - Separate simulation (`js/engine.js`), domain rules (`js/rules.js` or `js/types.js`), audio (`js/audio.js`), and DOM UI (`js/main.js`).
   - Use responsive high-DPI Canvas scaling (`Math.min(window.devicePixelRatio || 1, 2)`) and capped delta-time (`Math.min(0.05, dt)`).
   - Keep active HUD layouts compact (`<= 4` glanceable clusters) with accessible toggles (global audio mute, reduced screen shake, pause/settings).
   - Clear held keys and pointer state on `window.blur`, `document.visibilitychange` (auto-pause when hidden), and every modal transition.
   - Call `e.currentTarget.blur()` on HUD button click handlers so `Space` or `Enter` never re-triggers focused UI buttons during play.
   - Iterate over shallow entity snapshots (`[...entities]`) whenever hit or death callbacks can remove elements mid-loop.

4. **Test, Debug & Visually Verify**:
   - Run `node --check` on all JS modules and unit-test domain logic plus local asset existence/size.
   - Follow [references/testing-and-bug-checklist.md](references/testing-and-bug-checklist.md) to run headless Chrome Playwright checks across desktop (`1440×900`) and mobile (`375×812`) viewports, asserting HTTP `200`, `0` console/page errors, clean state transitions, and inspecting screenshots before finishing.

## References

- Common HTML5 game bugs, edge-case guards, and Playwright verification protocol: [references/testing-and-bug-checklist.md](references/testing-and-bug-checklist.md)

## Guardrails

- Keep genre, theme, art direction, and characters strictly driven by the user's prompt.
- Remove temporary `/tmp/` screenshots and server logs after verification; never commit temporary test artifacts into the repository.
