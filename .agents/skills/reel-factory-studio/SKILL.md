---
name: reel-factory-studio
description: Produces high-retention 9:16 vertical short-form videos (Instagram Reels, TikTok, YouTube Shorts) end-to-end with A/B hook variants, strict schema/WPM/safe-zone validation, bilingual EN/ZH SRT subtitles, FFmpeg/Remotion render plans, and a zero-CDN interactive 9:16 HTML Studio preview. Don't use for 16:9 event highlight montages (use youtube-event-montage), raw single-clip FFmpeg trims (use ffmpeg-video-editor), or standalone React animations without a short-form campaign (use remotion-video-studio).
---

# Reel Factory Studio

End-to-end short-form vertical video (`1080x1920`) production engine surpassing standard ReelFactory workflows with A/B hook testing, WPM & 9:16 safe-zone validation, bilingual captions, dual FFmpeg/Remotion export, and a local zero-CDN interactive Studio dashboard.

## Workflow

1. **Initialize Reel Blueprint (`init`)**:
   - Lock brand palette, mascot/logo asset, target platforms (`instagram_reels`, `tiktok`, `youtube_shorts`), 3 A/B hook variants, and timed scenes (`<= 90s`) in `reel.json`:
     ```bash
     python3 .agents/skills/reel-factory-studio/scripts/reel_studio.py init /tmp/reel.json \
       --title "Can a 6-Year-Old Train an AI Robot?" --brand "Orca Lab HK" --duration 24
     ```
2. **Validate Schema, Pacing & Safe Zones (`validate`)**:
   - Enforce `<= 90s` cap, exact scene-duration sum, sequential scene IDs, 3-second hook presence, speaking pace (`120–185 WPM`), and 9:16 UI safe-zone margins before rendering:
     ```bash
     python3 .agents/skills/reel-factory-studio/scripts/reel_studio.py validate /tmp/reel.json --json
     ```
3. **Preview & Approve in Zero-CDN 9:16 HTML Studio (`render-studio`)**:
   - Render an interactive phone-frame storyboard with toggleable IG Reels / TikTok / YouTube Shorts safe-zone overlays, A/B hook switcher, and scene approval gates:
     ```bash
     python3 .agents/skills/reel-factory-studio/scripts/reel_studio.py render-studio /tmp/reel.json --output /tmp/reel_studio.html
     ```
4. **Export Subtitles & Deterministic Render Script (`export-srt`, `compile-ffmpeg`)**:
   - Generate timed `.srt` subtitles (single-language or bilingual) and a ready-to-run `1080x1920` FFmpeg build script (`-14 LUFS` loudnorm, Ken Burns zoom, subtitle burn-in, 4:5 cover frame):
     ```bash
     python3 .agents/skills/reel-factory-studio/scripts/reel_studio.py export-srt /tmp/reel.json --output /tmp/reel.srt --bilingual
     python3 .agents/skills/reel-factory-studio/scripts/reel_studio.py compile-ffmpeg /tmp/reel.json --srt /tmp/reel.srt --output /tmp/render_reel.sh
     ```
   - For rich React motion graphics instead of FFmpeg filters, pass `reel.json` directly as props into `remotion-video-studio`.

## References

- JSON schema, 9:16 safe-zone pixel map & hook frameworks: [references/reel-schema-and-hooks.md](references/reel-schema-and-hooks.md)

## Guardrails

- Always run `validate` and obtain human approval in the Studio preview before rendering or publishing externally.
- Write temporary renders and studio HTML to `/tmp/` or an explicit `exports/` folder; never pollute skill directories with `__pycache__/` or rendered MP4s.
