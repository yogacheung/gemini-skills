#!/usr/bin/env python3
"""Reel Factory Studio: scaffold, validate (duration/WPM/safe-zone), export bilingual SRT, compile FFmpeg 9:16 render scripts, and render zero-CDN HTML Studio."""

from __future__ import annotations

import argparse
import html
import json
import shlex
import sys
from pathlib import Path
from typing import Any

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "resources" / "studio_template.html"
SAFE_BOX = {"x_min": 60, "x_max": 930, "y_min": 250, "y_max": 1520}


def load_reel(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Reel JSON not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "scenes" not in data:
        raise ValueError("Invalid reel JSON: missing 'scenes' array.")
    return data


def _fmt_srt(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, rem = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{rem:03d}"


def cmd_init(args: argparse.Namespace) -> int:
    total = float(args.duration)
    if total < 6 or total > 90:
        raise ValueError("Duration must be between 6 and 90 seconds for short-form Reels/Shorts.")
    s1 = round(min(3.0, total * 0.15), 1)
    s4 = round(min(4.0, total * 0.18), 1)
    mid = round((total - s1 - s4) / 2.0, 1)
    s3 = round(total - s1 - mid - s4, 1)

    reel: dict[str, Any] = {
        "schema_version": "1.0",
        "title": args.title,
        "target_duration_sec": total,
        "resolution": "1080x1920",
        "fps": 30,
        "brand": {
            "name": args.brand,
            "primary_hex": "#0B1120",
            "accent_hex": "#06B6D4",
            "logo_path": args.logo or "",
        },
        "platforms": ["instagram_reels", "tiktok", "youtube_shorts"],
        "hooks": [
            {"framework": "Proof-First", "text": args.title},
            {"framework": "Contrarian", "text": f"Stop doing generic tutorials — try {args.brand} instead."},
            {"framework": "Curiosity", "text": f"What happens when you test {args.title} in 90 minutes?"},
        ],
        "scenes": [
            {
                "id": 1,
                "duration_sec": s1,
                "headline": args.title,
                "visual_prompt": "Close-up pattern-interrupt demo shot with bold Cyber brand reveal",
                "asset_path": args.logo or "assets/scene1.png",
                "motion": "zoom_in",
                "voiceover_en": "Watch this real build come alive in seconds.",
                "caption_zh": "睇下幾秒內點樣將作品變成現實！",
                "safe_zone": SAFE_BOX,
                "approved": False,
            },
            {
                "id": 2,
                "duration_sec": mid,
                "headline": "The Problem",
                "visual_prompt": "Fast comparison shot highlighting why legacy approaches fail",
                "asset_path": args.logo or "assets/scene2.png",
                "motion": "pan_left",
                "voiceover_en": "Most classes stay stuck on passive screens instead of real hands-on engineering.",
                "caption_zh": "傳統課堂只係睇螢幕，缺少真正動手工程訓練。",
                "safe_zone": SAFE_BOX,
                "approved": False,
            },
            {
                "id": 3,
                "duration_sec": s3,
                "headline": "The Breakthrough",
                "visual_prompt": "Overhead hands-on sensor and AI reaction demo with crisp telemetry callout",
                "asset_path": args.logo or "assets/scene3.png",
                "motion": "zoom_out",
                "voiceover_en": "Here builders wire real sensors, test live AI vision, and iterate like engineers.",
                "caption_zh": "實戰接駁感應器同 AI 視覺，培養真正創科思維。",
                "safe_zone": SAFE_BOX,
                "approved": False,
            },
            {
                "id": 4,
                "duration_sec": s4,
                "headline": "Book Your Spot",
                "visual_prompt": "Clean end card with brand mascot and clear CTA inside safe zone",
                "asset_path": args.logo or "assets/scene4.png",
                "motion": "static",
                "voiceover_en": "Tap the link in bio or DM us today to reserve your seat.",
                "caption_zh": "立即點擊 Bio 連結或 DM 預約體驗名額！",
                "safe_zone": SAFE_BOX,
                "approved": False,
            },
        ],
        "distribution": {
            "caption_en": f"{args.title} — Built with {args.brand}.",
            "caption_zh": f"{args.title} — {args.brand} 實戰創科分享。",
            "hashtags": ["#Reels", "#AI", "#STEM", "#ShortFormVideo"],
        },
    }
    out = Path(args.reel_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(reel, indent=2) + "\n", encoding="utf-8")
    res = {"status": "PASS", "path": str(out), "scenes": len(reel["scenes"]), "duration_sec": total}
    print(json.dumps(res, indent=2) if args.json else f"Initialized reel blueprint: {out} ({total}s, {len(reel['scenes'])} scenes)")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    reel = load_reel(Path(args.reel_file))
    scenes = reel.get("scenes", [])
    findings: list[dict[str, Any]] = []

    if not scenes:
        findings.append({"severity": "HIGH", "rule": "EMPTY_SCENES", "message": "Reel must contain at least 1 scene."})

    total = round(sum(float(s.get("duration_sec", 0)) for s in scenes), 2)
    target = float(reel.get("target_duration_sec", total))
    if total > 90.0:
        findings.append({"severity": "HIGH", "rule": "MAX_DURATION", "message": f"Total duration {total}s exceeds 90s vertical short limit."})
    if abs(total - target) > 0.25:
        findings.append({"severity": "HIGH", "rule": "TIMING_MISMATCH", "message": f"Scene sum ({total}s) does not match target_duration_sec ({target}s)."})

    if not reel.get("hooks"):
        findings.append({"severity": "MEDIUM", "rule": "MISSING_AB_HOOKS", "message": "Provide at least 2-3 A/B hook variants for retention testing."})

    total_words = 0
    for idx, s in enumerate(scenes, start=1):
        if s.get("id") != idx:
            findings.append({"severity": "HIGH", "rule": "NON_SEQUENTIAL_ID", "message": f"Scene at index {idx} has id={s.get('id')} (expected {idx})."})
        dur = float(s.get("duration_sec", 0))
        if dur <= 0:
            findings.append({"severity": "HIGH", "rule": "INVALID_DURATION", "message": f"Scene {idx} duration must be > 0s."})
        if idx == 1 and dur > 3.5:
            findings.append({"severity": "MEDIUM", "rule": "SLOW_HOOK", "message": f"Scene 1 hook is {dur}s; keep opening hook <= 3.5s."})
        vo = str(s.get("voiceover_en") or "").strip()
        total_words += len(vo.split()) if vo else 0
        sz = s.get("safe_zone") or {}
        if sz.get("y_min", 0) < 250 or sz.get("y_max", 1920) > 1520 or sz.get("x_max", 1080) > 930:
            findings.append({"severity": "HIGH", "rule": "SAFE_ZONE_VIOLATION", "message": f"Scene {idx} safe_zone violates 1080x1920 IG/TikTok bounds (x<=930, y:250..1520)."})

    wpm = round((total_words / total) * 60.0, 1) if total > 0 else 0.0
    if total_words > 0 and (wpm < 90 or wpm > 210):
        findings.append({"severity": "MEDIUM", "rule": "WPM_OUT_OF_RANGE", "message": f"Estimated speaking pace is {wpm} WPM (recommended 120-185 WPM)."})

    high = sum(1 for f in findings if f["severity"] == "HIGH")
    med = sum(1 for f in findings if f["severity"] == "MEDIUM")
    status = "PASS" if high == 0 else "FAIL"
    res = {
        "status": status,
        "duration_sec": total,
        "scenes": len(scenes),
        "estimated_wpm": wpm,
        "summary": {"high": high, "medium": med, "total": len(findings)},
        "findings": findings,
    }
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Reel Validation: {status} (duration={total}s, scenes={len(scenes)}, wpm={wpm}, high={high}, medium={med})")
        for f in findings:
            print(f"  [{f['severity']}][{f['rule']}] {f['message']}")
    return 0 if status == "PASS" else 1


def cmd_export_srt(args: argparse.Namespace) -> int:
    reel = load_reel(Path(args.reel_file))
    cursor = 0.0
    blocks: list[str] = []
    for idx, s in enumerate(reel.get("scenes", []), start=1):
        start = cursor
        cursor += float(s.get("duration_sec", 0))
        lines = [str(s.get("voiceover_en") or "").strip()]
        if args.bilingual and s.get("caption_zh"):
            lines.append(str(s["caption_zh"]).strip())
        text = "\n".join(line for line in lines if line) or f"Scene {idx}"
        blocks.append(f"{idx}\n{_fmt_srt(start)} --> {_fmt_srt(cursor)}\n{text}\n")
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(blocks), encoding="utf-8")
    res = {"status": "PASS", "output": str(out), "cues": len(blocks), "bilingual": bool(args.bilingual)}
    print(json.dumps(res, indent=2) if args.json else f"Exported SRT: {out} ({len(blocks)} cues)")
    return 0


def cmd_compile_ffmpeg(args: argparse.Namespace) -> int:
    reel = load_reel(Path(args.reel_file))
    scenes = reel.get("scenes", [])
    out_mp4 = shlex.quote(args.mp4)
    srt_path = shlex.quote(args.srt) if args.srt else ""
    lines = [
        "#!/usr/bin/env bash",
        "set -euo pipefail",
        "# Generated by Reel Factory Studio (1080x1920 9:16, 30fps, -14 LUFS)",
        'WORK_DIR="${WORK_DIR:-/tmp/reel_build}"',
        'mkdir -p "$WORK_DIR"',
        'CONCAT_LIST="$WORK_DIR/concat.txt"',
        ': > "$CONCAT_LIST"',
    ]
    for s in scenes:
        sid = s["id"]
        dur = float(s["duration_sec"])
        asset = shlex.quote(str(s.get("asset_path") or f"assets/scene{sid}.png"))
        frames = max(1, int(round(dur * 30)))
        zoom = "zoompan=z='min(zoom+0.0008,1.12)':d=" + str(frames) + ":s=1080x1920:fps=30"
        lines.append(
            f'ffmpeg -y -loop 1 -i {asset} -t {dur} -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zoom},format=yuv420p" '
            f'-c:v libx264 -pix_fmt yuv420p "$WORK_DIR/scene_{sid}.mp4"'
        )
        lines.append(f"printf \"file '%s/scene_{sid}.mp4'\\n\" \"$WORK_DIR\" >> \"$CONCAT_LIST\"")

    sub_filter = f'-vf "subtitles={srt_path}:force_style=\'Alignment=2,MarginV=120,Fontsize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2\'" ' if srt_path else ""
    lines.append(
        f'ffmpeg -y -f concat -safe 0 -i "$CONCAT_LIST" {sub_filter}-c:v libx264 -crf 18 -preset medium -movflags +faststart {out_mp4}'
    )
    lines.append(f'ffmpeg -y -i {out_mp4} -ss 00:00:01 -vframes 1 "$WORK_DIR/cover_9x16.png"')
    lines.append(f'echo "Rendered Reel -> "{out_mp4}')

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out.chmod(0o755)
    res = {"status": "PASS", "script": str(out), "scenes": len(scenes), "target_mp4": args.mp4}
    print(json.dumps(res, indent=2) if args.json else f"Compiled FFmpeg render script: {out}")
    return 0


def cmd_render_studio(args: argparse.Namespace) -> int:
    reel = load_reel(Path(args.reel_file))
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    data_json = json.dumps(reel).replace("</", "<\\/")
    html_out = tpl.replace("__TITLE__", html.escape(str(reel.get("title") or "Reel"))).replace("__DATA_JSON__", data_json)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_out, encoding="utf-8")
    res = {"status": "PASS", "output": str(out), "bytes": out.stat().st_size}
    print(json.dumps(res, indent=2) if args.json else f"Rendered 9:16 Reel Studio: {out} ({res['bytes']} bytes)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Reel Factory Studio CLI for 9:16 vertical video planning, validation, SRT export, FFmpeg compilation, and HTML Studio preview.")
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a structured 9:16 reel.json blueprint with A/B hooks and timed scenes.")
    p_init.add_argument("reel_file", help="Destination reel JSON path.")
    p_init.add_argument("--title", required=True, help="Reel headline / hook title.")
    p_init.add_argument("--brand", default="Studio", help="Brand name.")
    p_init.add_argument("--duration", type=float, default=20.0, help="Total duration in seconds (6-90).")
    p_init.add_argument("--logo", default="", help="Optional logo/mascot asset path.")
    p_init.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_init.set_defaults(func=cmd_init)

    p_val = sub.add_parser("validate", help="Validate duration, timing sum, sequential IDs, WPM pacing, and 9:16 safe zones.")
    p_val.add_argument("reel_file", help="Path to reel JSON.")
    p_val.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_val.set_defaults(func=cmd_validate)

    p_srt = sub.add_parser("export-srt", help="Export timed .srt subtitles (single or bilingual).")
    p_srt.add_argument("reel_file", help="Path to reel JSON.")
    p_srt.add_argument("--output", "-o", required=True, help="Destination .srt path.")
    p_srt.add_argument("--bilingual", action="store_true", help="Include secondary caption_zh line.")
    p_srt.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_srt.set_defaults(func=cmd_export_srt)

    p_ff = sub.add_parser("compile-ffmpeg", help="Generate a deterministic 1080x1920 FFmpeg render bash script.")
    p_ff.add_argument("reel_file", help="Path to reel JSON.")
    p_ff.add_argument("--output", "-o", required=True, help="Destination .sh script path.")
    p_ff.add_argument("--mp4", default="/tmp/reel_final.mp4", help="Target output MP4 path.")
    p_ff.add_argument("--srt", default="", help="Optional .srt subtitle file to burn in.")
    p_ff.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_ff.set_defaults(func=cmd_compile_ffmpeg)

    p_st = sub.add_parser("render-studio", help="Render zero-CDN interactive 9:16 HTML Studio preview.")
    p_st.add_argument("reel_file", help="Path to reel JSON.")
    p_st.add_argument("--output", "-o", required=True, help="Destination HTML path.")
    p_st.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_st.set_defaults(func=cmd_render_studio)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
