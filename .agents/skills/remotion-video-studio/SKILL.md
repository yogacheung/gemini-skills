---
name: remotion-video-studio
description: Builds programmatic React and TypeScript motion-graphics videos with Remotion using real media/SVG assets, Composition, Sequence, and AbsoluteFill layouts, spring and interpolate frame timing, Studio and still-frame QA, and gated MP4, WebM, GIF, or OpenTimelineIO rendering. Don't use for editing raw camera/screen recordings (use ffmpeg-video-editor) or Python math animations (use manim-explainer).
---

# Remotion Video Studio

Create code-driven product demos, kinetic typography, data visualizations, and social clips in React and TypeScript with Remotion.

## Core Workflow

1. **Ground Pacing & Media Assets**:
   - Establish shot pacing, cut rhythm, typography hierarchy, and easing feel from strong motion-design references before writing JSX.
   - Cache real screenshots, photography, vector icons, or reference-grounded renders in `public/` rather than approximating subjects with flat untextured shapes.
2. **Deterministic Frame-Driven Architecture**:
   - Drive every transition from `useCurrentFrame()` and `useVideoConfig()` (`fps`, `width`, `height`, `durationInFrames`). Never use wall-clock timers (`setTimeout`, `Date.now()`, CSS `@keyframes`).
   - Register compositions in `src/Root.tsx` with `<Composition>`, layer with `<AbsoluteFill>`, and sequence timelines with `<Sequence from={...} durationInFrames={...}>`.
   - Use `spring({ frame, fps, config })` and clamped `interpolate(...)` for controlled motion without overshoot bugs.
3. **Preview & Still-Frame QA**:
   - Preview in local Remotion Studio using the project's pinned dependency (`npm exec -- remotion studio` or `npx --no-install remotion studio`) and inspect key frames with `remotion still` for alignment, asset sharpness, contrast, and layout clutter before encoding.
4. **Gated Output Rendering**:
   - Render into an ignored or `/tmp/` directory (e.g., `out/` or `/tmp/video.mp4`), never committing large binaries.
   - Supported exports: MP4 (`--codec h264`), WebM (`--codec vp8`/`vp9`), GIF (`--codec gif`), and OpenTimelineIO (`.otio`).

See ready-to-use `Root.tsx`, animated scene components, and CLI render flags in [references/remotion-patterns.md](references/remotion-patterns.md).
