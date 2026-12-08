#!/usr/bin/env python3
"""Parse SRT/VTT subtitle files to detect silent gaps, compute WPM pacing, and plan keep-segments."""

from __future__ import annotations

import argparse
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


def parse_timestamp_seconds(raw: str) -> float:
    norm = raw.strip().replace(",", ".")
    parts = norm.split(":")
    if len(parts) == 2:
        hours = 0
        minutes, seconds = int(parts[0]), float(parts[1])
    elif len(parts) == 3:
        hours, minutes, seconds = int(parts[0]), int(parts[1]), float(parts[2])
    else:
        raise ValueError(f"Unsupported timestamp: {raw}")
    return round(hours * 3600 + minutes * 60 + seconds, 3)


def format_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"


def parse_subtitles(text: str) -> list[dict[str, Any]]:
    cues: list[dict[str, Any]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        match = CUE_TIME_RE.search(lines[i])
        if not match:
            i += 1
            continue
        start_s = parse_timestamp_seconds(match.group("start"))
        end_s = parse_timestamp_seconds(match.group("end"))
        i += 1
        cue_text_lines: list[str] = []
        while i < len(lines) and lines[i].strip() != "":
            cue_text_lines.append(lines[i].strip())
            i += 1
        clean_text = TAG_RE.sub("", " ".join(cue_text_lines)).strip()
        words = len(re.findall(r"\b\w+\b", clean_text))
        cues.append(
            {
                "index": len(cues) + 1,
                "start_s": start_s,
                "end_s": end_s,
                "duration_s": round(max(0.0, end_s - start_s), 3),
                "words": words,
                "text": clean_text,
            }
        )
    return cues


def plan_cuts(
    cues: list[dict[str, Any]],
    min_gap_s: float,
    pad_s: float,
) -> dict[str, Any]:
    if not cues:
        return {
            "status": "FAIL",
            "error": "No valid SRT/VTT subtitle cues found.",
            "cues_count": 0,
            "silent_gaps": [],
            "keep_segments": [],
        }

    silent_gaps: list[dict[str, Any]] = []
    keep_segments: list[dict[str, Any]] = []

    cur_start = max(0.0, cues[0]["start_s"] - pad_s)
    cur_end = cues[0]["end_s"] + pad_s

    for prev, nxt in zip(cues, cues[1:]):
        gap = round(nxt["start_s"] - prev["end_s"], 3)
        if gap >= min_gap_s:
            silent_gaps.append(
                {
                    "start_s": prev["end_s"],
                    "end_s": nxt["start_s"],
                    "duration_s": gap,
                    "start_tc": format_timestamp(prev["end_s"]),
                    "end_tc": format_timestamp(nxt["start_s"]),
                }
            )
            keep_segments.append(
                {
                    "start_s": round(cur_start, 3),
                    "end_s": round(cur_end, 3),
                    "start_tc": format_timestamp(cur_start),
                    "end_tc": format_timestamp(cur_end),
                    "duration_s": round(max(0.0, cur_end - cur_start), 3),
                }
            )
            cur_start = max(0.0, nxt["start_s"] - pad_s)
            cur_end = nxt["end_s"] + pad_s
        else:
            cur_end = max(cur_end, nxt["end_s"] + pad_s)

    keep_segments.append(
        {
            "start_s": round(cur_start, 3),
            "end_s": round(cur_end, 3),
            "start_tc": format_timestamp(cur_start),
            "end_tc": format_timestamp(cur_end),
            "duration_s": round(max(0.0, cur_end - cur_start), 3),
        }
    )

    total_words = sum(c["words"] for c in cues)
    speech_duration_s = round(sum(c["duration_s"] for c in cues), 3)
    total_span_s = round(max(0.001, cues[-1]["end_s"] - cues[0]["start_s"]), 3)
    kept_duration_s = round(sum(s["duration_s"] for s in keep_segments), 3)
    wpm_speech = round((total_words / max(0.001, speech_duration_s)) * 60.0, 1)

    retake_candidates: list[dict[str, Any]] = []
    filler_cues: list[dict[str, Any]] = []
    for idx, cue in enumerate(cues):
        if FILLER_RE.search(cue["text"]):
            filler_cues.append({"index": cue["index"], "start_tc": format_timestamp(cue["start_s"]), "text": cue["text"]})
        if idx + 1 < len(cues):
            w1 = re.findall(r"[a-z0-9]+", cue["text"].lower())[:3]
            w2 = re.findall(r"[a-z0-9]+", cues[idx + 1]["text"].lower())[:3]
            if len(w1) == 3 and w1 == w2:
                retake_candidates.append(
                    {
                        "earlier_index": cue["index"],
                        "later_index": cues[idx + 1]["index"],
                        "start_tc": format_timestamp(cue["start_s"]),
                        "shared_prefix": " ".join(w1),
                    }
                )

    return {
        "status": "PASS",
        "cues_count": len(cues),
        "total_words": total_words,
        "speech_duration_s": speech_duration_s,
        "total_span_s": total_span_s,
        "kept_duration_s": kept_duration_s,
        "trimmed_dead_air_s": round(sum(g["duration_s"] for g in silent_gaps), 3),
        "wpm_speech": wpm_speech,
        "retake_candidates": retake_candidates,
        "filler_cues": filler_cues,
        "silent_gaps": silent_gaps,
        "keep_segments": keep_segments,
    }


def build_ffmpeg_concat_cmd(input_media: str, output_media: str, keep_segments: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    labels: list[str] = []
    for idx, seg in enumerate(keep_segments):
        parts.append(f"[0:v]trim=start={seg['start_s']}:end={seg['end_s']},setpts=PTS-STARTPTS[v{idx}]")
        parts.append(f"[0:a]atrim=start={seg['start_s']}:end={seg['end_s']},asetpts=PTS-STARTPTS[a{idx}]")
        labels.append(f"[v{idx}][a{idx}]")
    flt = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(keep_segments)}:v=1:a=1[outv][outa]"
    return (
        f'ffmpeg -hide_banner -i "{input_media}" -filter_complex "{flt}" '
        f'-map "[outv]" -map "[outa]" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k "{output_media}"'
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Parse .srt or .vtt subtitle files to detect silent dead-air gaps, compute WPM pacing, "
            "and emit clean keep-segment cut timestamps."
        )
    )
    parser.add_argument("subtitle_file", help="Path to an .srt or .vtt subtitle file.")
    parser.add_argument(
        "--min-gap",
        type=float,
        default=1.5,
        help="Minimum silent gap in seconds to split/cut (default: 1.5).",
    )
    parser.add_argument(
        "--pad",
        type=float,
        default=0.15,
        help="Padding in seconds kept around speech boundaries (default: 0.15).",
    )
    parser.add_argument(
        "--export-ffmpeg",
        nargs=2,
        metavar=("INPUT_MP4", "OUTPUT_MP4"),
        default=None,
        help="Include a dry-run FFmpeg trim+concat command for the planned keep segments.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON cut plan.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    path = Path(args.subtitle_file)

    if not path.is_file():
        msg = f"Subtitle file not found: {path}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8", errors="replace")
    cues = parse_subtitles(text)
    plan = plan_cuts(cues, min_gap_s=args.min_gap, pad_s=args.pad)
    plan["source"] = str(path)
    if args.export_ffmpeg and plan.get("status") == "PASS":
        plan["ffmpeg_command"] = build_ffmpeg_concat_cmd(
            args.export_ffmpeg[0], args.export_ffmpeg[1], plan["keep_segments"]
        )

    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        if plan["status"] != "PASS":
            print(f"ERROR: {plan.get('error')}", file=sys.stderr)
            return 1
        print(
            f"SRT Cut Plan: {path} (cues={plan['cues_count']}, words={plan['total_words']}, "
            f"WPM={plan['wpm_speech']}, dead_air={plan['trimmed_dead_air_s']}s)"
        )
        print("Silent Gaps Detected:")
        for g in plan["silent_gaps"]:
            print(f"  CUT  {g['start_tc']} -> {g['end_tc']} ({g['duration_s']}s)")
        print("Keep Segments:")
        for idx, seg in enumerate(plan["keep_segments"], start=1):
            print(f"  KEEP #{idx}: {seg['start_tc']} -> {seg['end_tc']} ({seg['duration_s']}s)")

    return 0 if plan["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
