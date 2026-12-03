---
name: manim-explainer
description: Creates Python mathematical, algorithmic, and technical explainer animations with Manim (Scene, MathTex, Transform), aligns scene durations to voiceover narration timing, muxes SRT subtitles, and isolates render artifacts outside the repository. Don't use for React web-stack videos (use remotion-video-studio) or trimming existing MP4 footage (use ffmpeg-video-editor).
---

# Manim Technical & Math Explainer Studio

Use this skill to author clean, deterministic Python `Manim` (Community Edition) explainer scenes for equations, algorithms, architecture diagrams, and data-structure walkthroughs.

## Core Workflow

1. **Structure Modular Scenes (`Scene`, `MathTex`, `Transform`)**:
   - Keep one focused concept per `Scene` subclass so individual beats render fast and can be re-timed independently.
   - Use `MathTex` for LaTeX equations (raw Python strings `r"..."`), `Text` for labels, and `Transform` / `TransformMatchingTex` to animate derivations smoothly without visual jumps.
   - Prevent overlapping elements with explicit `next_to`, `arrange`, `VGroup`, and `FadeOut` transitions.
2. **Align Scene Timing to Narration**:
   - Derive `run_time` and `self.wait(...)` durations from measured voiceover segment lengths (e.g., `segment_duration - animation_time`) so visuals land on spoken beats without drift.
3. **Isolate Render Outputs Outside the Repo**:
   - Always pass `--media_dir /tmp/manim_media` (or a `.gitignore`-excluded directory) so `media/videos/`, `media/Tex/`, and partial movie files never pollute `git status`.
   - Iterate fast at low quality (`-ql`, 480p15), then render final delivery at high quality (`-qh`, 1080p60).
4. **Mux Audio & `SRT` Subtitles**:
   - Combine the rendered scene video, voiceover audio track, and timed `.srt` captions into a clean final MP4 using non-destructive `ffmpeg` stream muxing.

See working Python `Scene` templates, narration-alignment helpers, and render/mux commands in [references/manim-scene-patterns.md](references/manim-scene-patterns.md).
