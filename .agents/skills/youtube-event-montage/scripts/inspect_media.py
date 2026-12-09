#!/usr/bin/env python3
"""Inspect media directory (photos & videos) and generate visual contact sheets."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}


def probe_video(path: Path) -> dict:
    out = subprocess.check_output(
        [
            FFPROBE, "-v", "quiet", "-print_format", "json",
            "-show_format", "-show_streams", str(path),
        ],
        text=True,
    )
    data = json.loads(out)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    rot = 0
    for sd in v.get("side_data_list", []):
        if "rotation" in sd:
            rot = sd["rotation"]
    return {
        "name": path.name,
        "path": str(path),
        "width": v.get("width", 0),
        "height": v.get("height", 0),
        "rotation": rot,
        "fps": v.get("r_frame_rate", ""),
        "duration": round(float(data.get("format", {}).get("duration", 0.0)), 2),
        "audio": (
            f"{a.get('codec_name')} {a.get('sample_rate')}Hz {a.get('channels')}ch"
            if a else "none"
        ),
    }


def probe_image(path: Path) -> dict:
    out = subprocess.check_output(
        [
            FFPROBE, "-v", "quiet", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(path),
        ],
        text=True,
    ).strip()
    w, h = (int(x) for x in out.split("x")) if "x" in out else (0, 0)
    return {
        "name": path.name,
        "path": str(path),
        "width": w,
        "height": h,
        "orientation": "L" if w >= h else "P",
    }


def build_contact_sheets(images: list[Path], videos: list[Path], out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    generated = []

    if images:
        for i, img in enumerate(images):
            th = out_dir / f"p_{i:02d}.jpg"
            subprocess.run(
                [
                    FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(img),
                    "-vf", "scale=320:240:force_original_aspect_ratio=decrease,"
                           "pad=320:240:(ow-iw)/2:(oh-ih)/2:color=#222222",
                    "-frames:v", "1", str(th),
                ],
                check=True,
            )
        per_sheet = 12
        for sheet_idx, start in enumerate(range(0, len(images), per_sheet), start=1):
            end = min(start + per_sheet - 1, len(images) - 1)
            sheet = out_dir / f"photos_{sheet_idx}.jpg"
            subprocess.run(
                [
                    FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    "-start_number", str(start),
                    "-i", str(out_dir / "p_%02d.jpg"),
                    "-vf", f"select=lte(n\\,{end - start}),tile=4x3",
                    "-frames:v", "1", str(sheet),
                ],
                check=True,
            )
            generated.append(str(sheet))

    if videos:
        rows = []
        for i, vid in enumerate(videos):
            info = probe_video(vid)
            dur = max(info["duration"], 0.5)
            pts = [dur * 0.1, dur * 0.35, dur * 0.65, dur * 0.88]
            thumbs = []
            for j, t in enumerate(pts):
                th = out_dir / f"c{i}_{j}.jpg"
                subprocess.run(
                    [
                        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                        "-ss", f"{t:.2f}", "-i", str(vid), "-frames:v", "1",
                        "-vf", "scale=320:180:force_original_aspect_ratio=decrease,"
                               "pad=320:180:(ow-iw)/2:(oh-ih)/2:black",
                        str(th),
                    ],
                    check=True,
                )
                thumbs.append(str(th))
            row = out_dir / f"clip_row_{i}.jpg"
            subprocess.run(
                [
                    FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", thumbs[0], "-i", thumbs[1], "-i", thumbs[2], "-i", thumbs[3],
                    "-filter_complex", "hstack=inputs=4", str(row),
                ],
                check=True,
            )
            rows.append(str(row))
        all_clips = out_dir / "clips_all.jpg"
        inputs = []
        for r in rows:
            inputs += ["-i", r]
        if len(rows) == 1:
            subprocess.run(["cp", rows[0], str(all_clips)], check=True)
        else:
            subprocess.run(
                [
                    FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                    *inputs, "-filter_complex", f"vstack=inputs={len(rows)}",
                    str(all_clips),
                ],
                check=True,
            )
        generated.append(str(all_clips))

    return generated


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Probe photos and videos in a folder and build visual contact sheets."
    )
    parser.add_argument("media_dir", type=Path, help="Directory containing source photos/videos")
    parser.add_argument(
        "--out-dir", type=Path, default=Path("/tmp/montage_inspect"),
        help="Output directory for contact sheets (default: /tmp/montage_inspect)",
    )
    parser.add_argument("--no-sheets", action="store_true", help="Only probe metadata; skip contact sheets")
    parser.add_argument("--json", action="store_true", help="Print structured JSON output")
    args = parser.parse_args()

    if not args.media_dir.is_dir():
        print(f"Error: directory not found: {args.media_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(p for p in args.media_dir.iterdir() if p.is_file() and not p.name.startswith("."))
    images = [p for p in files if p.suffix.lower() in IMAGE_EXTS]
    videos = [p for p in files if p.suffix.lower() in VIDEO_EXTS]

    report = {
        "media_dir": str(args.media_dir),
        "images": [probe_image(p) for p in images],
        "videos": [probe_video(p) for p in videos],
        "contact_sheets": [] if args.no_sheets else build_contact_sheets(images, videos, args.out_dir),
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Images ({len(report['images'])}):")
        for idx, im in enumerate(report["images"]):
            print(f"  P{idx:02d}: {im['name']} ({im['width']}x{im['height']} {im['orientation']})")
        print(f"Videos ({len(report['videos'])}):")
        for idx, vd in enumerate(report["videos"]):
            print(
                f"  V{idx:02d}: {vd['name']} ({vd['width']}x{vd['height']} rot={vd['rotation']} "
                f"{vd['duration']}s | {vd['audio']})"
            )
        if report["contact_sheets"]:
            print("Contact sheets:")
            for s in report["contact_sheets"]:
                print(f"  {s}")


if __name__ == "__main__":
    main()
