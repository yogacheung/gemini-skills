#!/usr/bin/env python3
"""Build a 1080p YouTube highlight montage from a declarative storyboard JSON."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"


def run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print("CMD FAILED:", " ".join(cmd), file=sys.stderr)
        print(res.stderr[-1500:], file=sys.stderr)
        sys.exit(1)


def get_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            FFPROBE, "-v", "quiet", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def get_img_dims(path: Path) -> tuple[int, int]:
    out = subprocess.check_output(
        [
            FFPROBE, "-v", "quiet", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(path),
        ],
        text=True,
    ).strip()
    w, h = out.split("x")
    return int(w), int(h)


def make_zoompan_expr(motion: str, frames: int, fps: int) -> str:
    if motion == "zoom_out":
        return f"zoompan=z='1.07-0.07*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={fps}"
    if motion == "pan_right":
        return f"zoompan=z='1.07':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={fps}"
    if motion == "pan_left":
        return f"zoompan=z='1.07':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={fps}"
    return f"zoompan=z='1.0+0.07*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={fps}"


def render_segment(seg: dict, out_seg: Path, fps: int) -> None:
    kind = seg["type"]
    src = Path(seg["path"])
    dur = float(seg["duration"])
    frames = int(round(dur * fps))

    if kind in ("photo", "card"):
        w, h = get_img_dims(src)
        aspect = w / max(h, 1)
        zp = make_zoompan_expr(seg.get("motion", "zoom_in"), frames, fps)
        if kind == "card" or aspect >= 1.65:
            vf = (
                f"scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop=3840:2160,{zp},format=yuv420p,setsar=1"
            )
            if seg.get("fade_out"):
                vf += f",fade=t=out:st={max(0.0, dur - 1.2):.2f}:d=1.2"
            run([
                FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src),
                "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                "-vf", vf, "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                "-video_track_timescale", "30000",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                str(out_seg),
            ])
        else:
            fc = (
                "[0:v]split=2[bg][fg];"
                "[bg]scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=3840:2160,boxblur=40:6,eq=brightness=-0.14[b];"
                "[fg]scale=3840:2080:force_original_aspect_ratio=decrease:flags=lanczos[f];"
                f"[b][f]overlay=(W-w)/2:(H-h)/2,{zp},format=yuv420p,setsar=1[v]"
            )
            run([
                FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src),
                "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
                "-video_track_timescale", "30000",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                str(out_seg),
            ])
    else:
        start = float(seg.get("start", 0.0))
        vol = float(seg.get("volume", 1.0 if kind == "intro" else 0.45))
        if kind == "intro":
            fc = (
                f"[0:v]scale=1920:1080:flags=lanczos,fps={fps},format=yuv420p,setsar=1[v];"
                f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol}[a]"
            )
        else:
            fc = (
                "[0:v]split=2[bg][fg];"
                "[bg]scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1920:1080,boxblur=25:5,eq=brightness=-0.14[b];"
                "[fg]scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos[f];"
                f"[b][f]overlay=(W-w)/2:(H-h)/2,fps={fps},format=yuv420p,setsar=1[v];"
                f"[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=120,volume={vol}[a]"
            )
        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
            "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-video_track_timescale", "30000",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(out_seg),
        ])


def xfade_chain(clips: list[Path], transitions: list[str | None], xfade_dur: float, out_path: Path) -> None:
    if len(clips) == 1:
        run(["cp", str(clips[0]), str(out_path)])
        return
    durs = [get_duration(c) for c in clips]
    inputs: list[str] = []
    for c in clips:
        inputs += ["-i", str(c)]
    vf_parts, af_parts = [], []
    cur_v, cur_a, cum_dur = "[0:v]", "[0:a]", durs[0]
    for idx in range(1, len(clips)):
        tr = transitions[idx] or "fade"
        offset = max(0.0, cum_dur - xfade_dur)
        next_v, next_a = f"[v{idx}]", f"[a{idx}]"
        vf_parts.append(f"{cur_v}[{idx}:v]xfade=transition={tr}:duration={xfade_dur}:offset={offset:.3f}{next_v}")
        af_parts.append(f"{cur_a}[{idx}:a]acrossfade=d={xfade_dur}:c1=tri:c2=tri{next_a}")
        cur_v, cur_a = next_v, next_a
        cum_dur = cum_dur + durs[idx] - xfade_dur
    run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(vf_parts + af_parts),
        "-map", cur_v, "-map", cur_a,
        "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-video_track_timescale", "30000",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        str(out_path),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a 1080p YouTube highlight montage from a storyboard JSON."
    )
    parser.add_argument("--storyboard", type=Path, required=True, help="Path to storyboard.json")
    parser.add_argument("--output", type=Path, required=True, help="Output MP4 file path")
    parser.add_argument(
        "--work-dir", type=Path, default=Path("/tmp/montage_build"),
        help="Temporary working directory for intermediate renders (default: /tmp/montage_build)",
    )
    parser.add_argument(
        "--only-segments", default="",
        help="Comma-separated 0-based segment indices to re-render incrementally (e.g. 29,36)",
    )
    args = parser.parse_args()

    spec = json.loads(args.storyboard.read_text(encoding="utf-8"))
    fps = int(spec.get("fps", 30))
    xfade_dur = float(spec.get("xfade_duration", 0.7))
    batch_size = max(2, int(spec.get("batch_size", 10)))
    segments = spec["segments"]

    segs_dir = args.work_dir / "segs"
    segs_dir.mkdir(parents=True, exist_ok=True)
    only_set = {int(x.strip()) for x in args.only_segments.split(",") if x.strip()}

    seg_paths: list[Path] = []
    for i, seg in enumerate(segments):
        p = segs_dir / f"seg_{i:02d}.mp4"
        seg_paths.append(p)
        if not only_set or i in only_set or not p.exists():
            render_segment(seg, p, fps)
            print(f"Rendered segment {i}/{len(segments) - 1}: {Path(seg['path']).name}")

    batch_files: list[Path] = []
    batch_trans: list[str | None] = [None]
    for b_idx, start in enumerate(range(0, len(segments), batch_size)):
        end = min(start + batch_size, len(segments))
        b_out = args.work_dir / f"batch_{b_idx}.mp4"
        needs_rebuild = (not only_set) or any(k in only_set for k in range(start, end)) or (not b_out.exists())
        if needs_rebuild:
            b_clips = seg_paths[start:end]
            b_tr = [None] + [segments[k].get("transition", "fade") for k in range(start + 1, end)]
            print(f"Stitching batch {b_idx + 1} (segments {start}..{end - 1})...")
            xfade_chain(b_clips, b_tr, xfade_dur, b_out)
        batch_files.append(b_out)
        if b_idx > 0:
            batch_trans.append(segments[start].get("transition", "fade"))

    stitched = args.work_dir / "stitched_master.mp4"
    print("Joining batches into stitched master...")
    xfade_chain(batch_files, batch_trans, xfade_dur, stitched)
    total_dur = get_duration(stitched)
    print(f"Stitched duration: {total_dur:.2f}s")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    bgm_cfg = spec.get("bgm")
    if bgm_cfg and bgm_cfg.get("source"):
        bgm_raw = args.work_dir / "bgm_raw.wav"
        bgm_cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error"]
        if bgm_cfg.get("start") is not None:
            bgm_cmd += ["-ss", str(bgm_cfg["start"])]
        if bgm_cfg.get("end") is not None:
            bgm_cmd += ["-to", str(bgm_cfg["end"])]
        bgm_cmd += ["-i", str(bgm_cfg["source"]), "-vn", "-ar", "48000", "-ac", "2", str(bgm_raw)]
        run(bgm_cmd)

        raw_dur = max(1.0, get_duration(bgm_raw))
        loop_xf = float(bgm_cfg.get("loop_crossfade", 2.5))
        delay_sec = float(bgm_cfg.get("delay_sec", 0.0))
        needed = max(5.0, total_dur - delay_sec)
        reps = max(1, int(needed / max(raw_dur - loop_xf, 1.0)) + 1)

        bgm_loop = args.work_dir / "bgm_loop.wav"
        if reps == 1:
            run(["cp", str(bgm_raw), str(bgm_loop)])
        else:
            inputs = []
            for _ in range(reps):
                inputs += ["-i", str(bgm_raw)]
            parts = []
            cur = "[0:a]"
            for r in range(1, reps):
                nxt = f"[m{r}]"
                parts.append(f"{cur}[{r}:a]acrossfade=d={loop_xf}:c1=tri:c2=tri{nxt}")
                cur = nxt
            run([
                FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                *inputs, "-filter_complex", ";".join(parts), "-map", cur,
                "-ar", "48000", "-ac", "2", str(bgm_loop),
            ])

        fade_in = float(bgm_cfg.get("fade_in", 1.5))
        fade_out = float(bgm_cfg.get("fade_out", 3.2))
        vol = float(bgm_cfg.get("volume", 0.52))
        delay_ms = int(round(delay_sec * 1000))
        fade_out_st = max(0.0, needed - fade_out)

        fc_final = (
            f"[1:a]atrim=0:{needed:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d={fade_in:.2f},afade=t=out:st={fade_out_st:.3f}:d={fade_out:.2f},"
            f"volume={vol:.2f},adelay={delay_ms}|{delay_ms},apad=whole_dur={total_dur:.3f}[bgm];"
            f"[0:a]apad=whole_dur={total_dur:.3f}[live];"
            "[live][bgm]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
        )
        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(stitched), "-i", str(bgm_loop),
            "-filter_complex", fc_final,
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(args.output),
        ])
    else:
        run([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(stitched),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(args.output),
        ])

    print(f"Final YouTube montage written to: {args.output} ({total_dur:.2f}s)")


if __name__ == "__main__":
    main()
