#!/usr/bin/env python3
"""Inspect media files via ffprobe and build safe dry-run FFmpeg trim/reframe commands."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

TIMESTAMP_RE = re.compile(r"^(?:\d+(?:\.\d+)?|\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?)$")
REFRAME_FILTERS: dict[str, str] = {
    "9:16": "crop=ih*9/16:ih,scale=1080:1920:flags=lanczos",
    "9:16-pad": "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black",
    "1:1": "crop=min(iw\\,ih):min(iw\\,ih),scale=1080:1080:flags=lanczos",
    "16:9": "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black",
}


def validate_timestamp(val: str) -> str:
    if not TIMESTAMP_RE.match(val.strip()):
        raise ValueError(f"Invalid timestamp '{val}'. Expected seconds or HH:MM:SS(.ms).")
    return val.strip()


def build_trim_command(
    input_path: str,
    start: str,
    end: str,
    output_path: str,
    accurate: bool = False,
) -> list[str]:
    s = validate_timestamp(start)
    e = validate_timestamp(end)
    if Path(input_path).resolve() == Path(output_path).resolve():
        raise ValueError("Refusing to overwrite input file in place; choose a distinct --output path.")
    cmd = ["ffmpeg", "-hide_banner", "-ss", s, "-to", e, "-i", input_path]
    if accurate:
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
            ]
        )
    else:
        cmd.extend(["-c", "copy"])
    cmd.append(output_path)
    return cmd


def build_reframe_command(
    input_path: str,
    aspect: str,
    output_path: str,
) -> list[str]:
    if aspect not in REFRAME_FILTERS:
        raise ValueError(f"Unsupported reframe preset '{aspect}'. Choose from: {', '.join(REFRAME_FILTERS)}.")
    if Path(input_path).resolve() == Path(output_path).resolve():
        raise ValueError("Refusing to overwrite input file in place; choose a distinct --output path.")
    return [
        "ffmpeg",
        "-hide_banner",
        "-i",
        input_path,
        "-vf",
        REFRAME_FILTERS[aspect],
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        output_path,
    ]


def probe_media(target: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {
            "status": "MISSING_DEPENDENCY",
            "error": "ffprobe is not installed or not on PATH. Install FFmpeg (e.g., brew install ffmpeg).",
        }
    if not target.is_file():
        return {
            "status": "FAIL",
            "error": f"Media file not found: {target}",
        }

    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(target),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "FAIL", "error": f"ffprobe failed: {exc}"}

    if proc.returncode != 0:
        return {
            "status": "FAIL",
            "error": f"ffprobe exited {proc.returncode}: {proc.stderr.strip()}",
        }

    try:
        raw = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return {"status": "FAIL", "error": f"Invalid ffprobe JSON: {exc}"}

    fmt = raw.get("format") or {}
    streams = raw.get("streams") or []
    summary_streams = []
    for st in streams:
        summary_streams.append(
            {
                "index": st.get("index"),
                "codec_type": st.get("codec_type"),
                "codec_name": st.get("codec_name"),
                "width": st.get("width"),
                "height": st.get("height"),
                "r_frame_rate": st.get("r_frame_rate"),
                "sample_rate": st.get("sample_rate"),
                "channels": st.get("channels"),
            }
        )

    return {
        "status": "PASS",
        "path": str(target),
        "format_name": fmt.get("format_name"),
        "duration_s": float(fmt["duration"]) if fmt.get("duration") else None,
        "size_bytes": int(fmt["size"]) if fmt.get("size") else target.stat().st_size,
        "bit_rate": int(fmt["bit_rate"]) if fmt.get("bit_rate") else None,
        "streams": summary_streams,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect local media files with ffprobe or generate dry-run FFmpeg trim/reframe commands "
            "without executing destructive writes."
        )
    )
    parser.add_argument("input", help="Path to the input media file.")
    parser.add_argument(
        "--plan-trim",
        nargs=2,
        metavar=("START", "END"),
        default=None,
        help="Generate a dry-run FFmpeg trim command for START..END (seconds or HH:MM:SS).",
    )
    parser.add_argument(
        "--accurate",
        action="store_true",
        help="With --plan-trim, plan a frame-accurate H.264/AAC re-encode instead of stream copy.",
    )
    parser.add_argument(
        "--plan-reframe",
        choices=tuple(REFRAME_FILTERS.keys()),
        default=None,
        help="Generate a dry-run FFmpeg reframe command (9:16, 9:16-pad, 1:1, 16:9).",
    )
    parser.add_argument(
        "--plan-loudnorm",
        action="store_true",
        help="Generate a dry-run EBU R128 loudnorm (-16 LUFS) normalization command.",
    )
    parser.add_argument(
        "--plan-contact-sheet",
        default=None,
        metavar="TILE",
        help="Generate a dry-run keyframe contact-sheet command (e.g., 4x4).",
    )
    parser.add_argument(
        "--output",
        default="/tmp/ffmpeg_output.mp4",
        help="Output path for planned FFmpeg commands (default: /tmp/ffmpeg_output.mp4).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.plan_trim or args.plan_reframe or args.plan_loudnorm or args.plan_contact_sheet:
        try:
            if args.plan_trim:
                cmd = build_trim_command(
                    args.input,
                    args.plan_trim[0],
                    args.plan_trim[1],
                    args.output,
                    accurate=args.accurate,
                )
                mode = "plan-trim"
            elif args.plan_reframe:
                cmd = build_reframe_command(args.input, args.plan_reframe, args.output)
                mode = "plan-reframe"
            elif args.plan_loudnorm:
                if Path(args.input).resolve() == Path(args.output).resolve():
                    raise ValueError("Refusing to overwrite input file in place; choose a distinct --output path.")
                cmd = [
                    "ffmpeg", "-hide_banner", "-i", args.input,
                    "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", args.output,
                ]
                mode = "plan-loudnorm"
            else:
                if not re.match(r"^\d+x\d+$", args.plan_contact_sheet):
                    raise ValueError("Contact sheet tile must match WxH (e.g., 4x4).")
                out_img = args.output if args.output != "/tmp/ffmpeg_output.mp4" else "/tmp/contact_sheet.jpg"
                cmd = [
                    "ffmpeg", "-hide_banner", "-i", args.input,
                    "-vf", f"fps=1/5,scale=320:-1,tile={args.plan_contact_sheet}",
                    "-frames:v", "1", out_img,
                ]
                mode = "plan-contact-sheet"
        except ValueError as exc:
            if args.json:
                print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2))
            else:
                print(f"ERROR: {exc}", file=sys.stderr)
            return 2

        payload = {
            "status": "PASS",
            "mode": mode,
            "dry_run": True,
            "command": cmd,
            "shell_preview": shlex.join(cmd),
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"[{mode} dry-run] {payload['shell_preview']}")
        return 0

    result = probe_media(Path(args.input))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Media Probe: {result['status']}")
        if result.get("error"):
            print(f"  Error: {result['error']}")
        else:
            print(f"  Path:     {result['path']}")
            print(f"  Duration: {result['duration_s']}s")
            print(f"  Size:     {result['size_bytes']} bytes")
            for st in result["streams"]:
                print(f"  Stream #{st['index']} ({st['codec_type']}): {st['codec_name']} {st['width']}x{st['height']}")

    if result["status"] == "PASS":
        return 0
    if result["status"] == "MISSING_DEPENDENCY":
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
