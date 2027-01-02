# Web Game Testing & Debugging Checklist

Run this checklist before reporting any HTML5 web game build or debug pass complete.

## 1. High-Frequency HTML5 Game Bugs to Audit

- **Mid-Loop Array Mutation (`splice` crash)**: Never iterate a live entity array by index when callbacks (chain hits, AoE bursts, death triggers) can remove another element. Iterate over a shallow snapshot (`for (const e of [...this.entities])`) and guard `if (!e || e.hp <= 0) continue;`.
- **Stuck Inputs on Focus Loss or Modals**: Clear `keys` and pointer state on `window.blur`, `document.visibilitychange`, pause, upgrade/shop overlays, game over, victory, and return-to-menu.
- **Focused HUD Button Hijacking `Space`/`Enter`**: Call `e.currentTarget.blur()` inside click handlers for HUD toggle buttons so gameplay hotkeys never re-click UI buttons.
- **Lingering Transient Overlays & Stuck Hover Tooltips**: Clear banner timers and hide wave banners, boss bars, and action docks on quit-to-menu, restart, and result screens. Track the hovered tooltip anchor element and dismiss floating tooltips on DOM re-renders (`innerHTML = ''`), `pointerdown`, `scroll`, `blur`, and any `mousemove` where `!anchor.isConnected || !anchor.contains(e.target)`.
- **DOM ID / CSS Class Drift**: Verify every `getElementById()` call in JS matches an `id="..."` in `index.html` and every rendered class name matches `style.css` so modals never throw `Cannot set properties of null` and SVGs/cards never render at unconstrained natural dimensions.
- **Unauthenticated Session 401 Noise**: Expose a `200 OK` session-probe endpoint (returning `{ user: null }` when signed out) instead of calling a `401`-throwing `/me` endpoint on initial page load.
- **i18n Export & Dynamic Re-Render Drift**: Ensure UI language switchers call the exact exported i18n setter, apply saved language on startup, re-render active dynamic views/tooltips on change, and pass a deterministic 100% translation-coverage script.
- **Multiplayer Role/Deck Pool Off-by-One & Mid-Game Quit Hangs**: Never pop a solo-only default role/slot when `playerConfigs` supplies all players; resolve pending prompts and active turns immediately when a player forfeits/quits mid-game.
- **Missing Favicon 404**: Include a local SVG or inline `data:image/svg+xml` favicon in `index.html` so browsers log `0` 404 console errors.
- **BGM Tempo Drift & Note Bursts**: Scheduling Web Audio notes with `setTimeout` or un-clamped `dt` causes music to speed up/slow down or burst after tab switches. Use an `AudioContext.currentTime` lookahead scheduler and reset `nextNoteTime` when `now - nextNoteTime > 0.25`.
- **Canvas `ctx.save()` / `ctx.restore()` Asymmetry & `source-atop` Box Artifact**: Keep `if (...)` guards identical around `save()` and `restore()` so the canvas stack never leaks alpha/transforms. For white sprite flashes, use `ctx.filter = 'brightness(...)'` (or an offscreen canvas) instead of `source-atop` `fillRect` on the main canvas, which tints a visible square over the background.
- **Hosted Broken Sprites & Unreachable Progression Gates**: Verify remote sprites have a multi-CDN fallback chain (and base64 inline core/boss assets in single-file builds), and run a deterministic JSON audit asserting every evolution/upgrade/shop requirement is reachable within its base entity's `maxLevel` and ID set.
- **Mobile Crowding & Rotation Overlap**: On narrow phones, apply a `worldScale` camera zoom-out and test both portrait (`390×844`) and landscape (`844×390`) plus tablet (`768×1024`) to confirm `0` HUD bounding-box overlaps.

## 2. Automated Verification Protocol

1. **Syntax, DOM Contract, Dataset & Asset Integrity**:
   - Run `node --check` on every JS module.
   - Script-verify all `getElementById()` IDs exist in `index.html`, all referenced local assets exist on disk with non-zero size, and all progression/unlock/evolution gates in `data/*.json` are reachable.
2. **Domain Unit & High-Load Soak/Stress Tests**:
   - Test core rules/math in a fast Node script.
   - Run a headless engine soak test (100–200 full AI games across base and expansion/variant modes) plus concurrent HTTP/WS burst, malformed JSON WS frame, and mid-game forfeit tests to guarantee `0` crashes, `0` hangs, and `0` `NaN` states.
3. **Playwright Headless Chrome Multi-Viewport E2E & Keyframe Visual QA**:
   - Serve the workspace on `127.0.0.1` and launch Playwright (`channel="chrome"` if Playwright's bundled Chromium is absent; set `UV_CACHE_DIR=/tmp/uv-cache` if `uv`'s default cache is restricted).
   - Assert HTTP `200`, **`0` `console.error` / `pageerror`**, and **`0` HUD overlaps** across desktop (`1440×900`), phone portrait (`390×844`), phone landscape (`844×390`), and tablet (`768×1024`) viewports.
   - Exercise state transitions: start run, pause/resume/settings sync, `window.blur` input reset, progression/shop/modals, victory, and game over -> play again.
   - Capture and visually inspect screenshots of gameplay, HUD layouts, and multi-phase animation keyframes (catching sprite flashes, particle occlusion, or anchor drift), then delete temporary `/tmp/` files.
