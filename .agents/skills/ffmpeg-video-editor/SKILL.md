---
name: ffmpeg-video-editor
description: Edits local video and audio files with FFmpeg and ffprobe including lossless trim/concat, silencedetect silence removal, EBU R128 loudnorm audio normalization, 9:16 Shorts/Reels reframing, and post-render verification via a deterministic probe/planner script. Don't use for React/TypeScript motion graphics (use remotion-video-studio), Python math animations (use manim-explainer), or transcript/subtitle cut planning (use video-transcript-cuts).
---

# FFmpeg Local Video Editor

Use this skill for deterministic, non-destructive local video/audio editing with `ffmpeg` and `ffprobe`. Never overwrite source media in place—always write outputs to a new file path.

## Standard Editing Loop

1. **Inspect Source First (`media_probe.py`)**:
   - Probe streams, resolution, FPS, codecs, duration, and audio sample rate before building any filtergraph:
     ```bash
     python3 .agents/skills/ffmpeg-video-editor/scripts/media_probe.py input.mp4 --json
     ```
2. **Plan Commands Before Rendering (Dry-Run)**:
   - Generate safe, non-destructive trim, `9:16` reframe, EBU R128 `loudnorm`, or keyframe contact-sheet commands:
     ```bash
     python3 .agents/skills/ffmpeg-video-editor/scripts/media_probe.py input.mp4 \
       --plan-trim 00:00:05 00:00:35 --output /tmp/clip.mp4

     python3 .agents/skills/ffmpeg-video-editor/scripts/media_probe.py input.mp4 \
       --plan-reframe 9:16 --output /tmp/short.mp4

     python3 .agents/skills/ffmpeg-video-editor/scripts/media_probe.py input.mp4 \
       --plan-loudnorm --output /tmp/norm.mp4

     python3 .agents/skills/ffmpeg-video-editor/scripts/media_probe.py input.mp4 \
       --plan-contact-sheet 4x4 --output /tmp/contact_sheet.jpg
     ```
   - Run `--help` for all options (`--json`, `--plan-trim`, `--plan-reframe`, `--plan-loudnorm`, `--plan-contact-sheet`, `--output`).
3. **Apply Verified FFmpeg Recipes**:
   - Consult [references/ffmpeg-recipes.md](references/ffmpeg-recipes.md) for stream-copy trims, concat demuxer lists, `silencedetect` silence removal, two-pass `loudnorm` (`I=-16:TP=-1.5:LRA=11`), and `9:16` crop/pad filters.
4. **Verify Post-Render Output**:
   - Run `media_probe.py <output.mp4>` after rendering to confirm non-zero duration, expected dimensions (`1080x1920` for `9:16`), and presence of both video and audio streams.

## Guardrails

- Never overwrite input footage in place; always pass a distinct output path.
- Prefer `-c copy` for fast lossless trims when exact frame-accurate re-encoding is not required.
- Write temporary concat lists and intermediate renders to `/tmp/` rather than the project repository.
