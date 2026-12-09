---
name: youtube-event-montage
description: Produces 16:9 1080p YouTube highlight videos from event photos, video clips, and optional music using visual contact-sheet inspection (inspect_media.py), project-specific creative planning, and post-render technical/visual verification. Don't use for single-clip trims or 9:16 Shorts (use ffmpeg-video-editor), transcript cuts (use video-transcript-cuts), or React motion graphics (use remotion-video-studio).
---

# YouTube Event Montage Editor

Turn a folder of mixed event photos, video clips, and optional music into a broadcast-ready 1080p YouTube highlight video (`1920x1080`, `30 fps`, H.264 High Profile, `-movflags +faststart`, EBU R128 `-16 LUFS`), tailoring the visual style, mood, effects, graphics, and audio treatment to each project.

## End-to-End Workflow

### 1. Inspect & Visually Curate Media First
Never assemble a video blindly—always inspect every photo and clip to catch rotated images, duplicates, and unrelated screenshots:
```bash
python3 scripts/inspect_media.py \
  /path/to/media_dir --out-dir /tmp/montage_inspect --json
```
- Review the generated contact sheets (`photos_*.jpg`, `clips_all.jpg`) before planning the edit.
- Verify orientation (upright vs. rotated) and exclude unrelated screenshots, blurry frames, or near-duplicates.
- Check for any event notes, draft scripts, or schedule documents (`.md`, `.txt`, `.docx`) in the folder to extract accurate event names, dates, chapters, and credits.

### 2. Define Project-Specific Style, Mood & Edit Plan
Because every YouTube project has its own aesthetic and tone, design and confirm the creative direction with the user before rendering:
- **Style & Mood:** Visual atmosphere, color grading, overlays/effects, framing treatment for mixed aspect ratios, typography, and motion style appropriate to the event (e.g., festive holiday, high-energy sports, minimal travel vlog, warm documentary).
- **Story Arc & Target Duration:** Pacing, chapter structure, key highlight clips, and approximate runtime (e.g., 2–5 minutes).
- **Audio & Music Strategy:** Background music source (user-provided track, royalty-free/synthesized BGM, or live clip audio only), voice/ambience mix balance, and audio ducking around dialogue or live performances.
- **Language & On-Screen Text:** Language(s) for titles, chapter markers, subtitles/captions, and end cards.
- For complex or multi-act edits, draft the plan (or an interactive HTML storyboard preview) and get user confirmation before rendering.

### 3. Produce & Render for YouTube (`1920x1080`)
Choose the rendering pipeline, effects, transitions, graphics, and audio filters that best fit the confirmed style and mood for the project:
- Export a YouTube-ready master: `1920x1080`, `30 fps`, H.264 High Profile (`yuv420p`), `-movflags +faststart`, stereo `48 kHz` AAC audio, and EBU R128 loudness normalization (`I=-16:TP=-1.5:LRA=11`).
- Keep any project-specific render scripts, generated graphics, subtitles, or audio stems in `/tmp/` so they can be iterated cleanly without cluttering the user's media folder.

### 4. Post-Render Verification
Always verify the rendered output technically and visually before reporting completion:
- **Technical stream & loudness check:** Confirm non-zero duration, `1920x1080` video stream, stereo `48 kHz` AAC audio, and EBU R128 loudness (`mean` near `-16` to `-19 dB`, `max` below `-1.0 dB`).
- **Visual contact sheet check:** Generate and visually inspect a 4×5 verification contact sheet across the rendered MP4 to confirm orientation, framing, color/effects consistency, transitions, and on-screen typography.

## Guardrails
- Never overwrite source photos, clips, or user-provided audio/video files in place.
- Keep all intermediate renders, contact sheets, generated assets, and temporary scripts in `/tmp/`—never inside the skill folder or user media directory.

## References & Scripts
- Storyboard JSON schema: [references/storyboard-schema.md](references/storyboard-schema.md)
- Media inspector & montage builder CLIs (`--help`): `scripts/inspect_media.py`, `scripts/build_montage.py`, `scripts/render_title_cards.py`, `scripts/render_animated_outro.py`
