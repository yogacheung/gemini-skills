#!/usr/bin/env python3
"""Render an Intro-matching 8-second animated Outro.mp4 with 30fps sparks & CJK/English typography."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
SWIFT = shutil.which("swift") or "/usr/bin/swift"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render an animated 1080p Outro.mp4 visually matching an existing Intro.mp4."
    )
    parser.add_argument("--intro", type=Path, required=True, help="Path to source Intro.mp4")
    parser.add_argument("--clip-start", type=float, default=6.3, help="Start sec in Intro.mp4 for clean animation")
    parser.add_argument("--clip-duration", type=float, default=2.2, help="Lead-in clip duration before spark burst")
    parser.add_argument("--duration", type=float, default=8.0, help="Total Outro.mp4 duration in seconds (default: 8.0)")
    parser.add_argument("--badge", default="", help="Top pill badge text")
    parser.add_argument("--title", required=True, help="Main outro headline text")
    parser.add_argument("--subtitle", default="", help="Subtitle / sponsor credit line")
    parser.add_argument("--cta", default="歡迎讚好・訂閱・分享給朋友！", help="Bottom CTA pill text")
    parser.add_argument("--output", type=Path, required=True, help="Destination path for Outro.mp4")
    args = parser.parse_args()

    if not args.intro.is_file():
        print(f"Error: intro video not found: {args.intro}", file=sys.stderr)
        sys.exit(1)

    overlay_swift = Path(__file__).resolve().with_name("outro_overlay.swift")
    if not overlay_swift.is_file():
        print(f"Error: missing helper script: {overlay_swift}", file=sys.stderr)
        sys.exit(1)

    with tempfile.TemporaryDirectory(prefix="montage_outro_") as tmp_str:
        tmp = Path(tmp_str)
        bg_a = tmp / "bg_a.mp4"
        bg_b = tmp / "bg_b.mp4"
        bg_full = tmp / "bg_full.mp4"
        sfx = tmp / "sfx.wav"
        raw_rgba = tmp / "overlay.rgba"

        subprocess.run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{args.clip_start:.2f}", "-t", f"{args.clip_duration:.2f}",
            "-i", str(args.intro),
            "-vf", "scale=1920:1080:flags=lanczos,fps=30,format=yuv420p,setsar=1",
            "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", str(bg_a),
        ], check=True)

        rem = max(2.0, args.duration - args.clip_duration + 0.5)
        subprocess.run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{args.clip_start:.2f}", "-t", f"{max(1.5, args.clip_duration - 0.3):.2f}",
            "-i", str(args.intro),
            "-vf", "setpts=3.3*PTS,fps=30,scale=1920:1080:flags=lanczos,boxblur=6:2,"
                   "eq=brightness=-0.24:saturation=1.25:contrast=1.1,vignette=angle=PI/3.5,format=yuv420p,setsar=1",
            "-t", f"{rem:.2f}", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", str(bg_b),
        ], check=True)

        offset = max(0.5, args.clip_duration - 0.35)
        subprocess.run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(bg_a), "-i", str(bg_b),
            "-filter_complex",
            f"[0:v][1:v]xfade=transition=fadewhite:duration=0.35:offset={offset:.2f},"
            f"trim=0:{args.duration:.2f},setpts=PTS-STARTPTS[v]",
            "-map", "[v]", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p",
            str(bg_full),
        ], check=True)

        subprocess.run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{args.clip_start:.2f}", "-t", "3.7", "-i", str(args.intro),
            "-af", f"aresample=48000,aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.4,"
                   f"afade=t=out:st=2.2:d=1.5,apad=whole_dur={args.duration:.2f}",
            str(sfx),
        ], check=True)

        cfg_path = tmp / "outro_cfg.json"
        cfg_path.write_text(json.dumps({
            "badge": args.badge,
            "title": args.title,
            "subtitle": args.subtitle,
            "cta": args.cta,
            "duration": args.duration,
            "burst_time": max(0.5, args.clip_duration - 0.25),
        }, ensure_ascii=False), encoding="utf-8")

        subprocess.run([SWIFT, str(overlay_swift), str(cfg_path), str(raw_rgba)], check=True)

        args.output.parent.mkdir(parents=True, exist_ok=True)
        fade_start = round(max(0.0, float(args.duration) - 1.2), 2)
        composite_filter = (
            f"[0:v][1:v]overlay=0:0:shortest=1,fade=t=out:st={fade_start}:d=1.2,format=yuv420p[v];"
            "[2:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]"
        )
        final_cmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(bg_full),
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1920x1080", "-r", "30", "-i", str(raw_rgba),
            "-i", str(sfx),
            "-filter_complex", composite_filter,
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
            str(args.output),
        ]
        subprocess.run(final_cmd, check=True)

    print(f"Rendered animated outro: {args.output}")


if __name__ == "__main__":
    main()
