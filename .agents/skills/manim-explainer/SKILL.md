---
name: manim-explainer
description: Creates Python mathematical, algorithmic, and technical explainer animations with Manim (Scene, MathTex, Transform), grounds diagrams in clean visual hierarchy and real SVG/data assets, aligns durations to voiceover timing, muxes SRT subtitles, and isolates render artifacts outside the repository. Don't use for React motion graphics (use remotion-video-studio) or trimming existing MP4 footage (use ffmpeg-video-editor).
---

# Manim Technical & Math Explainer Studio

Author clean, deterministic Python `Manim` (Community Edition) explainer scenes for equations, algorithms, architecture diagrams, and data-structure walkthroughs.

## Core Workflow

1. **Plan Visual Hierarchy & Real Inputs**:
   - Design clear visual hierarchy, color restraint, and spatial flow modeled on proven technical diagrams and explainers before coding scenes.
   - Import clean SVGs (`SVGMobject`) or real datasets/curves when depicting real systems or measurements instead of stacking overlapping boxes.
2. **Structure Modular Scenes (`Scene`, `MathTex`, `Transform`)**:
   - Keep one concept per `Scene` subclass so beats render fast and re-time independently.
   - Use `MathTex` with raw strings (`r"..."`), `Text` for labels, and `Transform` / `TransformMatchingTex` for smooth derivations.
   - Prevent overlap with explicit `next_to`, `arrange`, `VGroup`, and `FadeOut` transitions.
3. **Align Scene Timing to Narration**:
   - Compute `run_time` and `self.wait(...)` from measured voiceover segment lengths (`segment_duration - animation_time`) so visuals hit spoken beats without drift.
4. **Isolate Renders & Inspect Early**:
   - Pass `--media_dir /tmp/manim_media` (or a `.gitignore`-excluded folder) so rendered caches never pollute `git status`.
   - Iterate at low quality (`-ql`, 480p15), inspect key frames for overlap, contrast, and legibility, then render final output at high quality (`-qh`, 1080p60).
5. **Mux Audio & `SRT` Subtitles**:
   - Combine video, voiceover, and timed `.srt` captions via non-destructive `ffmpeg` stream muxing.

See working Python `Scene` templates, narration-alignment helpers, and render/mux commands in [references/manim-scene-patterns.md](references/manim-scene-patterns.md).
