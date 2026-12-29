---
name: comic-to-anime-video
description: Converts ordered comic, manga, or illustrated-page batches and PDFs into animated story videos via a local 5-stage pipeline (reading-order ingestion, two-pass per-panel VLM storyboarding, face-safe keyframe redraw, image-to-video motion clips, and chunked FFmpeg assembly with automated quality gates). Don't use for simple clip trimming (use ffmpeg-video-editor), React motion graphics (use remotion-video-studio), or interactive 2D sprites (use desktop-sprite-animator).
---

# Comic-to-Anime Video Workflow

Converts ordered comic folders, multi-image batches, or PDFs into **animated story videos** rather than static pan-and-zoom slideshows, running locally on Apple Silicon (32 GB+) or CUDA hosts.

## 1. Probe Stack Readiness

Verify FFmpeg encoders, local Ollama vision/director models, and cached diffusion weights before running any stage:

```bash
python3 .agents/skills/comic-to-anime-video/scripts/check_anime_stack.py --json
```

If no storyboard director model is registered, build one from [resources/Modelfile.comic-director](resources/Modelfile.comic-director) (`ollama create comic-director -f ...`).

## 2. Five-Stage Pipeline Architecture

| Stage | Objective | Workflow Invariant |
| :--- | :--- | :--- |
| **1. Ordered Ingestion** | Load folders, image batches, or PDFs in strict `LTR` or `RTL` reading order. | Trim dark viewer margins (10–60 px) before gutter detection; split double-page spreads (`W/H > 1.35`) in reading order. |
| **2. Two-Pass Storyboarding** | Produce per-shot visual summary, redraw prompt, action-only motion prompt, and dialogue JSON. | **Pass 1** scans a contact sheet for story continuity and character palette. **Pass 2** inspects **one panel at a time** to prevent context bleed. Never emit `"cut to"` or unseen characters. |
| **2.5 Keyframe Redraw** | Convert monochrome or halftone panels into clean full-color keyframes before animation. | Use **outer bubble-polygon masking only**—never run per-glyph dark-stroke erasers across faces/eyes. Keep redraw prompts compact (`< 65` tokens, moderate CFG). |
| **3. Image-to-Video (I2V)** | Animate each keyframe into a continuous `.mp4` scene clip. | Feed **borderless** diffusion-sized frames (multiples of 32, biased toward upper-quarter faces). Use **action-only 25–45 word prompts**—never inject absent characters from a global bible. |
| **4. Chunked Assembly** | Normalize and stitch clips, `.srt` captions, and optional TTS/BGM into the final MP4. | Batch `xfade`/`acrossfade` transitions (`<= 10` clips per batch) and checkpoint every clip for `--resume` and `--continue-on-error`. |

## 3. Memory & Quality Gates

- **Sequential Model Eviction (`max_loaded_models=1` on <= 32 GB hosts):** Unload the VLM (`keep_alive: 0`) before loading the keyframe model; clear GPU/MPS caches (`gc.collect()` + cache flush) before loading the I2V model. Never keep multiple heavy models resident concurrently.
- **No Pillarboxed Inputs:** Black bars around a panel bias I2V models toward frozen static slides.
- **Automated Per-Clip Gate:** Score every generated clip against its start keyframe for **structural fidelity** (catches scene-cut hallucinations), **salient region/face retention** (catches dissolved faces), and **minimum motion delta** (catches frozen clips). Auto-retry failed clips with tightened guidance and log scores in the storyboard JSON.

## Anti-Rationalization Rules

- Do **not** ship pan-and-zoom slideshows as animated video; keep animatic previews strictly for pacing tests or CI smoke checks.
- Do **not** paste multi-character bibles into solo-shot I2V prompts; keep global continuity inside Stage 2 storyboarding.
- Do **not** feed raw B&W halftone panels directly into I2V at high CFG; colorize/clean keyframes first.

## Verification Gate

- Confirm runtime readiness with `check_anime_stack.py --json`.
- Run fast non-slow unit tests and report exact pass counts.
- Inspect a 3-frame strip (`t=0%, 50%, 95%`) on representative scenes (human or local VLM) for intact faces, zero extra characters, and genuine motion.
- Validate final MP4 with `ffprobe` (codec, pixel format, resolution, duration, audio stream) and state processed vs. skipped pages/scenes.
