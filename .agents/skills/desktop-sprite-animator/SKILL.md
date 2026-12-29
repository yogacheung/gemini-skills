---
name: desktop-sprite-animator
description: Guides reference-grounded 2D character, mascot, prop, and transparent overlay animation—covering online visual/motion study, multi-pose chroma-key matting, sub-component extraction, measured-anchor VFX, adaptive low-power Canvas/WebGL rendering, and contact-sheet QA. Don't use for full 3D engines (use cross-platform-game-stack) or raw video editing (use ffmpeg-video-editor).
---

# Desktop Sprite & Overlay Animator

Use this skill for any project that builds or animates 2D characters, mascots, props, or transparent overlays with low CPU/GPU overhead and crisp HiDPI visuals.

## 1. Ground Designs in Visual & Motion References

Before generating assets or coding motion, lock a compact 5-line study brief (full protocol in [references/real-reference-research-guide.md](references/real-reference-research-guide.md)):
- **Existing subjects:** gather multi-angle stills and motion clips to study proportions, lighting, joint pivots, and timing.
- **Original/virtual subjects:** map each moving part to real-world physical analogs (locomotion, cloth, optics, sparks) and established animation timing principles.
- **Deliverable brief:** record subject type, references studied, silhouette/palette rules, measured anchor coordinates, and banned placeholder primitives.

## 2. Multi-Pose Asset & Matting Pipeline

1. **Cohesive Assets Only:** Use raster/vector artwork or cleanly extracted alpha sub-components—never mix flat geometric primitives (`ctx.arc`, `fillRect`, raw font glyphs) over polished art.
2. **Distinct State Poses:** Provide at least `idle` plus `active` (and optional `standby`) poses with smooth alpha cross-fades instead of sliding one static image.
3. **Chroma-Key Matting & Despill:** Use a flat shadowless backdrop absent from the subject (`#00FF00` default; `#FF00FF` for green subjects). Run border BFS flood-fill, interior hole seeding, 1–2 px edge feathering, despill, and tight crop at 2× display resolution. On macOS, run the zero-dependency helper:
   ```bash
   swiftc -O -module-cache-path /tmp/swift-cache .agents/skills/desktop-sprite-animator/scripts/matte_sprite.swift -o /tmp/matte_sprite
   /tmp/matte_sprite input.jpg output.png 640
   ```
4. **Measure Exact Pixel Anchors:** Record real hand, emitter, hilt, eye, or shield coordinates directly on the final transparent sprite before attaching any procedural effect.

## 3. Z-Layered VFX & Adaptive Low-Power Rendering

- **Behind-subject atmosphere:** Keep broad glows, halos, and ambient ribbons strictly **behind** the sprite so lineart and faces stay crisp.
- **Anchor-locked foreground FX:** Limit foreground draws to tapered, optically plausible effects locked to measured emitters/edges and matching the subject archetype.
- **Crisp HiDPI, Low Footprint:** Keep `dpr = Math.min(window.devicePixelRatio || 1, 2)` for sharp lines. Save CPU/GPU via sleep-timed scheduling (`setTimeout` -> `requestAnimationFrame` when target FPS < 30, paused when hidden), lazy asset loading/eviction, bounded particle pools, and disabling heavy `backdrop-filter: blur` in Eco mode.
- **Overlay Hygiene:** Enable renderer background throttling, build DOM via `textContent`, block unexpected navigation/popups, and validate magic bytes plus size caps on user-supplied images.

## 4. Verification Gate

- Render an offscreen multi-state contact sheet (`idle`, `active`, secondary/alert states) over realistic dark and light backdrops.
- Inspect visually (human or local VLM) against the reference brief: reject chroma halos, clipped limbs, unanchored VFX, stiff linear motion, or clashing geometric stand-ins.
- Run the target project's native syntax and unit checks and report pass counts.
