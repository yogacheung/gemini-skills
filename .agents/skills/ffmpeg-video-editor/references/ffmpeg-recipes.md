# FFmpeg Editing Recipes Reference

Verified, non-destructive `ffmpeg` and `ffprobe` patterns for local video workflows.

## 1. Stream Inspection (`ffprobe`)

```bash
ffprobe -v quiet -print_format json -show_format -show_streams input.mp4
```

## 2. Fast Lossless Trim vs. Frame-Accurate Trim

```bash
# Lossless keyframe-aligned trim (instant)
ffmpeg -hide_banner -ss 00:00:10 -to 00:00:45 -i input.mp4 -c copy output_trim.mp4

# Frame-accurate re-encoded trim (H.264 + AAC, web-compatible yuv420p)
ffmpeg -hide_banner -ss 00:00:10 -to 00:00:45 -i input.mp4 \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart output_accurate.mp4
```

## 3. Concatenating Clips (`concat` Demuxer)

Create `/tmp/concat_list.txt`:
```text
file '/abs/path/clip1.mp4'
file '/abs/path/clip2.mp4'
```

Run concat:
```bash
ffmpeg -hide_banner -f concat -safe 0 -i /tmp/concat_list.txt -c copy output_joined.mp4
```

## 4. Silence Detection (`silencedetect`)

```bash
ffmpeg -hide_banner -i input.mp4 -af "silencedetect=noise=-35dB:d=0.6" -f null -
```

Use the reported `silence_start` / `silence_end` intervals to build clean trim segments.

## 5. EBU R128 Audio Normalization (`loudnorm`)

```bash
# Single-pass loudness normalization (-16 LUFS target for web/YouTube/podcasts)
ffmpeg -hide_banner -i input.mp4 -c:v copy \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:a aac -b:a 192k output_norm.mp4
```

## 6. Vertical `9:16` Shorts / Reels Reframe (`1080x1920`)

```bash
# Center-crop 16:9 landscape footage to 9:16 vertical
ffmpeg -hide_banner -i input.mp4 \
  -vf "crop=ih*9/16:ih,scale=1080:1920:flags=lanczos" \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart output_short_crop.mp4

# Letterbox/pad 16:9 footage onto blurred 9:16 background (preserves full horizontal frame)
ffmpeg -hide_banner -i input.mp4 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black" \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart output_short_pad.mp4
```
