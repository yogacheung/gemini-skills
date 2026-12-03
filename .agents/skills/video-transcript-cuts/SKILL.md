---
name: video-transcript-cuts
description: Plans transcript-driven video edits using keyframe contact sheets, Whisper or Gemini timestamped SRT/VTT subtitles, dead-air and retake cut-list (EDL/JSON) planning, and subtitle burn-in via a deterministic SRT/VTT cut planner script. Don't use for raw FFmpeg filter encoding without transcript analysis (use ffmpeg-video-editor).
---

# Video Transcript & Cut-List Planner

Use this skill when editing talking-head, screencast, tutorial, or interview videos from transcripts and subtitles—identifying dead air, repeated takes, pacing spikes, and generating clean keep/cut segments before rendering.

## Workflow

1. **Generate Keyframe Contact Sheet (Optional Visual Anchor)**:
   - Extract a lightweight thumbnail grid for visual scene verification without loading full video frames:
     ```bash
     ffmpeg -hide_banner -i input.mp4 -vf "fps=1/5,scale=320:-1,tile=4x4" -frames:v 1 /tmp/contact_sheet.jpg
     ```
2. **Produce Timestamped Transcript (`SRT` / `VTT`)**:
   - Transcribe locally with Whisper (`whisper input.mp4 --output_format srt --output_dir /tmp`) or with Gemini multimodal audio/video transcription outputting standard `HH:MM:SS,mmm --> HH:MM:SS,mmm` cues.
3. **Run Deterministic Cut Planner (`srt_cut_planner.py`)**:
   - Parse `.srt` or `.vtt` files to detect long silent gaps, compute words-per-minute (WPM) pacing, and output merged keep-segments (JSON or human-readable EDL):
     ```bash
     python3 .agents/skills/video-transcript-cuts/scripts/srt_cut_planner.py /tmp/captions.srt
     python3 .agents/skills/video-transcript-cuts/scripts/srt_cut_planner.py /tmp/captions.srt \
       --min-gap 1.5 --pad 0.15 --json
     ```
   - Run `--help` to inspect all options (`--min-gap`, `--pad`, `--json`).
4. **Flag Retakes & Filler Cues**:
   - Review adjacent transcript cues for repeated sentence starts (false starts / retakes) and drop the earlier take while keeping the cleanest delivery.
5. **Burn In Subtitles (Optional Final Pass)**:
   - Apply styled subtitle burn-in to a new output file:
     ```bash
     ffmpeg -hide_banner -i edited.mp4 \
       -vf "subtitles=/tmp/captions.srt:force_style='FontName=Arial,FontSize=20,Outline=2'" \
       -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy /tmp/edited_subtitled.mp4
     ```
