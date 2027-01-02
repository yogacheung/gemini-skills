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
2. **Cache Grounded Local Assets & Resilient Fallbacks**:
   - Ground silhouettes, proportions, and motion arcs in real visual references before building sprites or environments (for deep sprite matting/anchor prep, pair with `desktop-sprite-animator`).
   - Store cohesive raster/vector assets under `assets/` (via a deterministic downloader in `scripts/` when fetching externally) and normalized JSON under `data/` for zero runtime CORS or network flakiness.
   - For hosted or single-file HTML deployments that reference external sprite catalogs, wire a multi-CDN image fallback chain (`jsdelivr` → raw origin → alternate mirror) and inline core/boss sprites as base64 data URIs so hosted pages never show broken images.
   - Measure actual sprite anchor points (muzzles, hands, hitboxes, emitters)—or run an alpha-pixel head/bounds scanner for facing-aware cosmetic overlays—before attaching effects, hats, or projectiles.
   - Add an inline SVG `<link rel="icon">` in `index.html` to prevent `/favicon.ico` 404 console errors.
3. **Enforce Game Loop, Audio Clock, Responsive Viewport, HUD & Input Hygiene**:
   - Separate simulation (`js/engine.js`), domain rules (`js/rules.js` or `js/types.js`), audio (`js/audio.js`), and DOM UI (`js/main.js`).
   - Build a playable fixed-timestep core **Game Loop** first (`Math.min(0.05, dt)`), with responsive **Game Feel** (80–120ms input buffering, coyote time for platformers, 30–90ms hit-stop, trauma² screen shake gated by a reduced-shake toggle, and 3-tier figure-ground **Game Visuals** contrast) plus soft-lock-free **Level Design** metrics.
   - Drive synthesized Web Audio BGM from an `AudioContext.currentTime` lookahead clock (never raw `setTimeout` chains or unclamped `dt` accumulation) and clamp catch-up after `visibilitychange` so music never drifts, bursts, or changes tempo on tab switches or lag spikes.
   - Use responsive high-DPI Canvas scaling (`Math.min(window.devicePixelRatio || 1, 2)`) plus a `worldScale` camera zoom-out on compact phones so portrait and landscape touch playfields never feel cramped.
   - Keep active HUD layouts compact (`<= 4` glanceable clusters) with translucent mobile bars, `env(safe-area-inset-*)` padding, and accessible toggles (global audio mute, reduced screen shake, pause/settings, exit confirmation).
   - Keep `ctx.save()` / `ctx.restore()` guard conditions 100% symmetric in every Canvas draw helper, and use `ctx.filter = 'brightness(...)'` (or an offscreen canvas) for white sprite hit/evolution flashes instead of `source-atop` `fillRect` on the main canvas (which paints a translucent square over the background).
   - Clear held keys, pointer state, and floating hover tooltips on `window.blur`, `document.visibilitychange`, DOM re-renders (`innerHTML = ''`), `pointerdown`, `scroll`, and every modal transition (since `mouseleave` never fires on replaced DOM nodes).
   - Lock async actions with a `busy` guard while decision modals await confirmation, and always provide a fallback close/confirm action so modals never freeze unclosable.
   - Replace OS-inconsistent emoji in primary HUD badges with dedicated SVG icons constrained by explicit CSS dimensions; avoid silent placeholder SVGs when real assets were requested.
   - Call `e.currentTarget.blur()` on HUD button click handlers so `Space` or `Enter` never re-triggers focused UI buttons during play.
   - Iterate over shallow entity snapshots (`[...entities]`) whenever hit or death callbacks can remove elements mid-loop.
   - For multiplayer rooms with optional AI bot fill, allow the host to start with bot backfill when fewer humans join, and treat confirmed mid-game player quit as clean forfeit/elimination (resolving pending prompts and active turns so the match never hangs).

4. **Automated Dataset Audits, Playtesting & Multi-Viewport Visual QA (Evidence Gate)**:
   - Run `node --check` on all JS modules, assert every `getElementById()` in JS exists in `index.html`, validate local asset existence/size, run a deterministic dataset integrity script to catch unreachable progression gates (e.g., an evolution/craft requiring `LV 100` on a unit capped at `maxLevel: 50`), and verify 100% i18n key/description coverage when multi-language is supported.
   - Run an **Automated Playtest** driving real keyboard/pointer inputs through start → active gameplay → win/lose → restart (verifying zero soft-locks, zero `NaN` state, and bounded entity counts), plus headless soak/stress tests (100–200 AI games).
   - Follow [references/testing-and-bug-checklist.md](references/testing-and-bug-checklist.md) to run headless Chrome Playwright checks across desktop (`1440×900`), phone portrait (`390×844`), phone landscape (`844×390`), and tablet (`768×1024`) viewports, asserting HTTP `200`, `0` console/page errors, `0` HUD bounding-box overlaps, clean state transitions, and visually inspecting gameplay & animation keyframes for clipping, contrast, and anchor alignment before finishing.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "Skip the greybox/prototype loop and polish art first." | Pretty art cannot rescue a broken core loop or soft-locked level; prove the playable loop and metrics first. |
| "It loaded without errors, so no need to send real gameplay inputs." | A splash screen passing HTTP 200 hides input freezes, hit-box bugs, and restart leaks; always playtest real inputs. |
| "Add permanent heavy screen shake with no toggle." | Uncontrolled shake causes motion sickness; use damped `trauma^2` shake with an accessible reduced-shake toggle. |

## References

- Common HTML5 game bugs, edge-case guards, and Playwright verification protocol: [references/testing-and-bug-checklist.md](references/testing-and-bug-checklist.md)

## Guardrails

- Keep genre, theme, art direction, and characters strictly driven by the user's prompt.
- Remove temporary `/tmp/` screenshots and server logs after verification; never commit test artifacts.
