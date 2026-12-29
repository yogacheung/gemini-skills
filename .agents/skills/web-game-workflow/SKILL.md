---
name: web-game-workflow
description: Standardizes the end-to-end engineering workflow for HTML5 web games—brief locking, local asset caching and measured anchors, Canvas/HUD architecture, input hygiene, and automated Playwright desktop/mobile QA—without assuming genre, style, or characters. Don't use for shooter-specific combat/VFX mechanics (use arena-shooter-craft) or Game Design Bible planning alone (use game-design-studio).
---

# Web Game Engineering Workflow

Standardizes building, debugging, and verifying responsive 60 FPS HTML5 web games across any genre, art style, or character set chosen by the user.

## Workflow

1. **Lock User-Driven Brief**:
   - Take **genre**, **visual style**, and **characters/theme** from the user's request; never carry over defaults from prior projects.
   - For multi-phase builds, pair with `game-design-studio` for a Game Design Bible and task tracker.
2. **Cache Grounded Local Assets**:
   - Ground silhouettes, proportions, and motion arcs in real visual references before building sprites or environments (for deep sprite matting/anchor prep, pair with `desktop-sprite-animator`).
   - Store cohesive raster/vector assets under `assets/` (via a deterministic downloader in `scripts/` when fetching externally) and normalized JSON under `data/` for zero runtime CORS or network flakiness.
   - Measure actual sprite anchor points (muzzles, hands, hitboxes, emitters) before attaching effects or projectiles.
   - Add an inline SVG `<link rel="icon">` in `index.html` to prevent `/favicon.ico` 404 console errors.
3. **Enforce Engine, HUD & Input Hygiene**:
   - Separate simulation (`js/engine.js`), domain rules (`js/rules.js` or `js/types.js`), audio (`js/audio.js`), and DOM UI (`js/main.js`).
   - Use responsive high-DPI Canvas scaling (`Math.min(window.devicePixelRatio || 1, 2)`) and capped delta-time (`Math.min(0.05, dt)`).
   - Keep active HUD layouts compact (`<= 4` glanceable clusters) with accessible toggles (global audio mute, reduced screen shake, pause/settings, exit confirmation).
   - Clear held keys, pointer state, and floating hover tooltips on `window.blur`, `document.visibilitychange`, DOM re-renders (`innerHTML = ''`), `pointerdown`, `scroll`, and every modal transition (since `mouseleave` never fires on replaced DOM nodes).
   - Lock async actions with a `busy` guard while decision modals await confirmation, and always provide a fallback close/confirm action so modals never freeze unclosable.
   - Replace OS-inconsistent emoji in primary HUD badges with dedicated SVG icons constrained by explicit CSS dimensions; avoid silent placeholder SVGs when real assets were requested.
   - Call `e.currentTarget.blur()` on HUD button click handlers so `Space` or `Enter` never re-triggers focused UI buttons during play.
   - Iterate over shallow entity snapshots (`[...entities]`) whenever hit or death callbacks can remove elements mid-loop.
   - For multiplayer rooms with optional AI bot fill, allow the host to start with bot backfill when fewer humans join, and treat confirmed mid-game player quit as clean forfeit/elimination (resolving pending prompts and active turns so the match never hangs).

4. **Test, Debug & Visually Verify**:
   - Run `node --check` on all JS modules, assert every `getElementById()` in JS exists in `index.html`, validate local asset existence/size, and verify 100% i18n key/description coverage when multi-language is supported.
   - Run headless engine soak/stress tests (100–200 full AI games + concurrent HTTP/WS malformed-payload & mid-game forfeit checks) to catch off-by-one pool bugs, `NaN` state, or turn deadlocks.
   - Follow [references/testing-and-bug-checklist.md](references/testing-and-bug-checklist.md) to run headless Chrome Playwright checks across desktop (`1440×900`) and mobile (`375×812`) viewports, asserting HTTP `200`, `0` console/page errors, clean state transitions, and visually inspecting screenshots for clipping, contrast, and anchor alignment before finishing.

## References

- Common HTML5 game bugs, edge-case guards, and Playwright verification protocol: [references/testing-and-bug-checklist.md](references/testing-and-bug-checklist.md)

## Guardrails

- Keep genre, theme, art direction, and characters strictly driven by the user's prompt.
- Remove temporary `/tmp/` screenshots and server logs after verification; never commit test artifacts.
