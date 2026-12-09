# Web Game Testing & Debugging Checklist

Run this checklist before reporting any HTML5 web game build or debug pass complete.

## 1. High-Frequency HTML5 Game Bugs to Audit

- **Mid-Loop Array Mutation (`splice` crash)**: Never iterate a live entity array by index when callbacks (chain hits, AoE bursts, death triggers) can remove another element. Iterate over a shallow snapshot (`for (const e of [...this.entities])`) and guard `if (!e || e.hp <= 0) continue;`.
- **Stuck Inputs on Focus Loss or Modals**: Clear `keys` and pointer state on `window.blur`, `document.visibilitychange`, pause, upgrade/shop overlays, game over, victory, and return-to-menu.
- **Focused HUD Button Hijacking `Space`/`Enter`**: Call `e.currentTarget.blur()` inside click handlers for HUD toggle buttons so gameplay hotkeys never re-click UI buttons.
- **Lingering Transient Overlays**: Clear banner timers and hide wave banners, boss bars, and action docks on quit-to-menu, restart, and result screens.
- **Missing Favicon 404**: Include an inline `data:image/svg+xml` favicon in `index.html` so browsers log `0` 404 console errors.

## 2. Automated Verification Protocol

1. **Syntax & Asset Integrity**:
   - Run `node --check` on every JS module.
   - Validate local data JSON and verify every referenced asset path exists on disk with non-zero size.
2. **Domain Unit Tests**:
   - Test core math (damage/multiplier rules, cooldowns, stat caps) in a fast Node script.
3. **Playwright Headless Chrome E2E Suite**:
   - Serve the workspace on `127.0.0.1` and launch Playwright (`channel="chrome"` if Playwright's bundled Chromium is absent; set `UV_CACHE_DIR=/tmp/uv-cache` if `uv`'s default cache is restricted).
   - Assert HTTP `200` and **`0` `console.error` / `pageerror`** across desktop (`1440×900`) and mobile (`375×812`) viewports.
   - Exercise state transitions: start run, pause/resume/settings sync, `window.blur` input reset, progression/modals, victory, and game over -> play again.
   - Capture screenshots of key UI states and gameplay to inspect layout and readability, then delete temporary `/tmp/` files.
