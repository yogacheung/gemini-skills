#!/usr/bin/env python3
"""Generate a zero-CDN interactive HTML video storyboard from SRT/VTT captions or cut-plan JSON."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

CUE_TIME_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})\s*-->\s*(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>")
FILLER_RE = re.compile(r"\b(?:um+|uh+|er+|ah+|you know|basically|literally)\b", re.IGNORECASE)
TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "resources" / "storyboard_template.html"


def parse_ts(raw: str) -> float:
    parts = raw.strip().replace(",", ".").split(":")
    if len(parts) == 2:
        return round(int(parts[0]) * 60 + float(parts[1]), 3)
    if len(parts) == 3:
        return round(int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2]), 3)
    raise ValueError(f"Unsupported timestamp: {raw}")


def fmt_tc(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms_total, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def _opening_fingerprint(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())[:4]


def scenes_from_subtitles(text: str, min_gap_s: float) -> list[dict[str, Any]]:
    lines = text.splitlines()
    raw_cues: list[dict[str, Any]] = []
    i = 0
    while i < len(lines):
        m = CUE_TIME_RE.search(lines[i])
        if not m:
            i += 1
            continue
        start_s = parse_ts(m.group("start"))
        end_s = parse_ts(m.group("end"))
        i += 1
        body: list[str] = []
        while i < len(lines) and lines[i].strip() != "":
            body.append(lines[i].strip())
            i += 1
        clean = TAG_RE.sub("", " ".join(body)).strip()
        raw_cues.append({"start_s": start_s, "end_s": end_s, "text": clean})

    scenes: list[dict[str, Any]] = []
    for idx, cue in enumerate(raw_cues):
        if idx > 0:
            prev_end = raw_cues[idx - 1]["end_s"]
            gap = round(cue["start_s"] - prev_end, 3)
            if gap >= min_gap_s:
                scenes.append(
                    {
                        "id": f"gap-{idx}",
                        "kind": "gap",
                        "title": f"Silent Gap ({gap:.1f}s)",
                        "start_s": prev_end,
                        "end_s": cue["start_s"],
                        "start_tc": fmt_tc(prev_end),
                        "end_tc": fmt_tc(cue["start_s"]),
                        "duration_s": gap,
                        "text": f"[Dead air detected: {gap:.2f}s >= {min_gap_s:.2f}s threshold]",
                        "keep": False,
                        "flags": ["dead-air"],
                        "notes": "",
                        "thumbnail": None,
                    }
                )

        flags: list[str] = []
        if FILLER_RE.search(cue["text"]):
            flags.append("filler")
        if idx + 1 < len(raw_cues):
            fp_cur = _opening_fingerprint(cue["text"])
            fp_nxt = _opening_fingerprint(raw_cues[idx + 1]["text"])
            if len(fp_cur) >= 3 and fp_cur[:3] == fp_nxt[:3]:
                flags.append("possible-retake")

        dur = round(max(0.0, cue["end_s"] - cue["start_s"]), 3)
        scenes.append(
            {
                "id": f"scene-{idx + 1}",
                "kind": "speech",
                "title": f"Scene {idx + 1}",
                "start_s": cue["start_s"],
                "end_s": cue["end_s"],
                "start_tc": fmt_tc(cue["start_s"]),
                "end_tc": fmt_tc(cue["end_s"]),
                "duration_s": dur,
                "text": cue["text"],
                "keep": "possible-retake" not in flags,
                "flags": flags,
                "notes": "",
                "thumbnail": None,
            }
        )
    return scenes


def scenes_from_json(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict):
        items = raw.get("scenes") or raw.get("keep_segments") or []
    elif isinstance(raw, list):
        items = raw
    else:
        raise ValueError("JSON input must be a list of scenes or an object with 'scenes'/'keep_segments'.")

    scenes: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        start_s = float(item.get("start_s", 0.0))
        end_s = float(item.get("end_s", start_s))
        dur = round(max(0.0, float(item.get("duration_s", end_s - start_s))), 3)
        scenes.append(
            {
                "id": str(item.get("id") or f"scene-{idx}"),
                "kind": str(item.get("kind") or "speech"),
                "title": str(item.get("title") or f"Scene {idx}"),
                "start_s": start_s,
                "end_s": end_s,
                "start_tc": str(item.get("start_tc") or fmt_tc(start_s)),
                "end_tc": str(item.get("end_tc") or fmt_tc(end_s)),
                "duration_s": dur,
                "text": str(item.get("text") or ""),
                "keep": bool(item.get("keep", True)),
                "flags": list(item.get("flags") or []),
                "notes": str(item.get("notes") or ""),
                "thumbnail": item.get("thumbnail"),
            }
        )
    return scenes


def attach_thumbnails(scenes: list[dict[str, Any]], thumbs_dir: Path | None) -> None:
    if not thumbs_dir or not thumbs_dir.is_dir():
        return
    imgs = sorted(
        p for p in thumbs_dir.iterdir()
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    )
    speech_idx = 0
    for sc in scenes:
        if sc["kind"] != "speech":
            continue
        if speech_idx < len(imgs) and not sc.get("thumbnail"):
            sc["thumbnail"] = str(imgs[speech_idx])
        speech_idx += 1


def render_html(
    title: str,
    source_name: str,
    scenes: list[dict[str, Any]],
    video_src: str | None,
) -> str:
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    safe_title = html.escape(title)
    safe_source = html.escape(source_name)
    data_json = json.dumps(
        {
            "title": title,
            "source": source_name,
            "video": video_src or "",
            "scenes": scenes,
        }
    ).replace("</", "<\\/")

    video_block = ""
    if video_src:
        safe_v = html.escape(video_src, quote=True)
        video_block = (
            '<section class="player-wrap">'
            f'<video id="previewVideo" controls preload="metadata" src="{safe_v}"></video>'
            '<div class="player-hint">Click any scene timecode to seek preview</div>'
            "</section>"
        )

    return (
        tpl.replace("__TITLE__", safe_title)
        .replace("__SOURCE__", safe_source)
        .replace("__VIDEO_BLOCK__", video_block)
        .replace("__DATA_JSON__", data_json)
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build a zero-CDN interactive HTML video storyboard with visual timeline, "
            "keep/cut toggles, director notes, retake/dead-air badges, EDL JSON export, "
            "and dynamic FFmpeg cut command generation."
        )
    )
    parser.add_argument("input_file", help="Path to an .srt, .vtt, or cut-plan .json file.")
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Destination HTML path (e.g., /tmp/storyboard.html).",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Storyboard title (defaults to input filename stem).",
    )
    parser.add_argument(
        "--video",
        default=None,
        help="Optional video file path or URL for click-to-seek preview.",
    )
    parser.add_argument(
        "--thumbnails-dir",
        default=None,
        help="Optional directory of ordered scene thumbnail images (.jpg/.png/.webp).",
    )
    parser.add_argument(
        "--min-gap",
        type=float,
        default=1.5,
        help="Silent gap threshold in seconds when reading .srt/.vtt (default: 1.5).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON build summary.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    src = Path(args.input_file)
    if not src.is_file():
        msg = f"Input file not found: {src}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    try:
        if src.suffix.lower() == ".json":
            scenes = scenes_from_json(json.loads(src.read_text(encoding="utf-8")))
        else:
            scenes = scenes_from_subtitles(src.read_text(encoding="utf-8", errors="replace"), args.min_gap)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        if args.json:
            print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not scenes:
        msg = f"No scenes or subtitle cues found in {src}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    attach_thumbnails(scenes, Path(args.thumbnails_dir) if args.thumbnails_dir else None)
    title = args.title or src.stem.replace("_", " ").replace("-", " ").title()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    html_doc = render_html(title=title, source_name=src.name, scenes=scenes, video_src=args.video)
    out.write_text(html_doc, encoding="utf-8")

    summary = {
        "status": "PASS",
        "output": str(out),
        "bytes": out.stat().st_size,
        "scenes": len(scenes),
        "kept_default": sum(1 for s in scenes if s["keep"]),
        "flagged_count": sum(1 for s in scenes if s["flags"]),
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"Built Interactive Storyboard: {out} ({summary['bytes']} bytes, "
            f"{summary['scenes']} scenes, {summary['flagged_count']} flagged)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
