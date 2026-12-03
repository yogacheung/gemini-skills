---
name: remotion-video-studio
description: Builds programmatic React and TypeScript motion-graphics videos with Remotion using Composition, Sequence, and AbsoluteFill layouts, spring and interpolate frame timing, local Studio preview, and gated MP4, WebM, GIF, or OpenTimelineIO rendering. Don't use for editing existing raw camera/screen recordings (use ffmpeg-video-editor) or Python math animations (use manim-explainer).
---

# Remotion Video Studio

Use this skill when creating code-driven product demos, kinetic typography, data visualizations, or social clips in React and TypeScript using Remotion.

## Architecture & Timing Rules

1. **Deterministic Frame-Driven Rendering**:
   - Drive every visual transition from `useCurrentFrame()` and `useVideoConfig()` (`fps`, `width`, `height`, `durationInFrames`).
   - Never rely on wall-clock timers (`setTimeout`, `Date.now()`, CSS `@keyframes`) because Remotion renders frames out of order in parallel.
2. **Composable Scene Structure**:
   - Register videos in `src/Root.tsx` using `<Composition id="..." component={...} durationInFrames={...} fps={30} width={1920} height={1080} defaultProps={...} />`.
   - Stack layers with `<AbsoluteFill>` and offset scene timelines with `<Sequence from={...} durationInFrames={...}>`.
   - Use `spring({ frame, fps, config })` and `interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" })` for smooth motion without overshoot bugs.
3. **Preview Before Full Render**:
   - Launch the local Remotion Studio using the project's pinned dependency (`npm exec -- remotion studio` or `npx --no-install remotion studio`) and inspect key frames with `remotion still` before encoding a full video.
4. **Gated Output Rendering**:
   - Render outputs into an ignored or `/tmp/` directory (e.g., `out/` or `/tmp/video.mp4`), never committing large rendered binaries into Git.
   - Supported exports: MP4 (`--codec h264`), WebM (`--codec vp8`/`vp9`), GIF (`--codec gif`), and OpenTimelineIO (`.otio`) edit timelines for downstream NLE finishing.

See ready-to-use `Root.tsx`, animated scene components, and CLI render flags in [references/remotion-patterns.md](references/remotion-patterns.md).
