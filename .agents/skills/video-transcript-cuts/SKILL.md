---
name: video-transcript-cuts
description: Plans transcript-driven video edits using keyframe contact sheets, Whisper or Gemini timestamped SRT/VTT subtitles, dead-air/retake cut-list (EDL/JSON) planning, zero-CDN interactive HTML storyboards with keep/cut toggles and FFmpeg export, and subtitle burn-in. Don't use for raw FFmpeg filter encoding without transcript analysis (use ffmpeg-video-editor).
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
   - Transcribe locally on CPU with `faster-whisper` (`int8`, no GPU or API key required):
     ```bash
     python3 -c "from faster_whisper import WhisperModel; m=WhisperModel('base', device='cpu', compute_type='int8'); print([(round(s.start,2), round(s.end,2), s.text) for s in m.transcribe('input.mp4')[0]])"
     ```
   - Or use OpenAI `whisper` CLI (`whisper input.mp4 --output_format srt --output_dir /tmp`) or Gemini multimodal audio/video transcription outputting standard `HH:MM:SS,mmm --> HH:MM:SS,mmm` cues.
   - If summarizing developer/tutorial videos, verify any mentioned GitHub, PyPI, or npm package names exist before recommending them.
3. **Run Deterministic Cut Planner (`srt_cut_planner.py`)**:
   - Parse `.srt` or `.vtt` files to detect long silent gaps, retake candidates, filler words, and WPM pacing, and optionally emit a dry-run FFmpeg cut command:
     ```bash
     python3 .agents/skills/video-transcript-cuts/scripts/srt_cut_planner.py /tmp/captions.srt \
       --min-gap 1.5 --pad 0.15 --export-ffmpeg input.mp4 /tmp/cut.mp4 --json
     ```
4. **Generate Interactive HTML Storyboard (`scripts/build_storyboard.py`)**:
   - Build a zero-CDN interactive browser storyboard with a visual timeline, click-to-seek video preview (`--video`), Keep/Cut toggles, retake/dead-air badges, director notes, EDL JSON export, and one-click FFmpeg command copy:
     ```bash
     python3 .agents/skills/video-transcript-cuts/scripts/build_storyboard.py /tmp/captions.srt \
       --output /tmp/storyboard.html --title "Episode 1 Cut Review"
     ```
5. **Burn In Subtitles (Optional Final Pass)**:
   - Apply styled subtitle burn-in to a new output file:
     ```bash
     ffmpeg -hide_banner -i edited.mp4 \
       -vf "subtitles=/tmp/captions.srt:force_style='FontName=Arial,FontSize=20,Outline=2'" \
       -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy /tmp/edited_subtitled.mp4
     ```
