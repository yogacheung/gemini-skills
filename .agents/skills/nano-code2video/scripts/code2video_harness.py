#!/usr/bin/env python3
"""Deterministic harness for nano-code2video: probe, init, audit, and Visual Critic contact sheets."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

VALID_STACKS = {"blender", "threejs", "python2d", "glsl"}


def probe_environment() -> dict[str, Any]:
    """Detect available local render tools without guessing."""
    tools = ["ffmpeg", "ffprobe", "blender", "node", "python3"]
    found = {t: shutil.which(t) for t in tools}
    recommended = []
    if found["blender"]:
        recommended.append("blender")
    if found["node"]:
        recommended.append("threejs")
    if found["python3"]:
        recommended.append("python2d")
    if found["node"] or found["python3"]:
        recommended.append("glsl")
    return {
        "status": "ok",
        "tools": {k: {"available": bool(v), "path": v} for k, v in found.items()},
        "recommended_stacks": recommended,
    }


def build_plan(title: str, stack: str, duration: float, fps: int) -> dict[str, Any]:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "video-scene"
    d1 = round(duration * 0.30, 2)
    d2 = round(duration * 0.45, 2)
    d3 = round(max(0.5, duration - d1 - d2), 2)
    return {
        "schema_version": "1.0",
        "id": slug,
        "title": title,
        "stack": stack,
        "fps": fps,
        "duration_sec": duration,
        "resolution": {"width": 1280, "height": 720},
        "preview_resolution": {"width": 640, "height": 360},
        "shots": [
            {
                "id": "shot-01",
                "start_sec": 0.0,
                "duration_sec": d1,
                "goal": "Establishing shot introducing primary subject and visual scale.",
                "camera": "Slow dolly-in from 35 deg elevation",
                "lighting": "High-contrast key + subtle cool rim light",
                "critic_anchor": "Subject centered with >=10% safe margin; crisp silhouette against dark backdrop.",
            },
            {
                "id": "shot-02",
                "start_sec": d1,
                "duration_sec": d2,
                "goal": "Core dynamic action or mechanism demonstration.",
                "camera": "Smooth 45 deg orbit tracking active motion",
                "lighting": "Accent pulse highlighting moving components",
                "critic_anchor": "Motion clearly legible across mid-frames; zero clipping or Z-fighting.",
            },
            {
                "id": "shot-03",
                "start_sec": round(d1 + d2, 2),
                "duration_sec": d3,
                "goal": "Resolution hold and clean title/call-to-action end frame.",
                "camera": "Gentle pull-back settle to hero framing",
                "lighting": "Balanced studio key with soft vignette",
                "critic_anchor": "Final frame stable, legible, and free of abrupt cut artifacts.",
            },
        ],
    }


def scaffold_scene_file(plan: dict[str, Any], out_dir: Path) -> Path:
    """Create a minimal, parameterized starter scene script for the selected stack."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stack = plan["stack"]
    if stack == "blender":
        p = out_dir / "scene_main.py"
        p.write_text(
            '"""Parameterized Blender (bpy) starter scene for nano-code2video."""\n\n'
            "PARAMS = {\n"
            f'    "TITLE": "{plan["title"]}",\n'
            f'    "FPS": {plan["fps"]},\n'
            f'    "DURATION_SEC": {plan["duration_sec"]},\n'
            '    "RESOLUTION": (640, 360),\n'
            '    "SAMPLES": 16,\n'
            '    "SEED": 42,\n'
            '    "CAMERA_POS": (5.5, -5.5, 3.8),\n'
            '    "KEY_LIGHT_ENERGY": 450.0,\n'
            "}\n\n"
            "def build_scene(params: dict) -> None:\n"
            "    import bpy\n"
            "    bpy.ops.wm.read_factory_settings(use_empty=True)\n"
            "    scene = bpy.context.scene\n"
            "    scene.render.fps = params['FPS']\n"
            "    scene.frame_start = 1\n"
            "    scene.frame_end = int(params['FPS'] * params['DURATION_SEC'])\n"
            "    scene.render.resolution_x, scene.render.resolution_y = params['RESOLUTION']\n"
            "    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.2, location=(0, 0, 0))\n"
            "    bpy.ops.object.light_add(type='AREA', location=(4, -3, 5))\n"
            "    bpy.context.active_object.data.energy = params['KEY_LIGHT_ENERGY']\n"
            "    bpy.ops.object.camera_add(location=params['CAMERA_POS'])\n"
            "    scene.camera = bpy.context.active_object\n\n"
            'if __name__ == "__main__":\n'
            "    build_scene(PARAMS)\n",
            encoding="utf-8",
        )
        return p

    if stack in ("threejs", "glsl"):
        p = out_dir / "scene_main.html"
        p.write_text(
            "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"UTF-8\"/>\n"
            f"<title>{plan['title']}</title>\n"
            "<style>body{margin:0;background:#0a0f1a;overflow:hidden;}canvas{display:block;width:100vw;height:100vh;}</style>\n"
            "</head><body><canvas id=\"stage\"></canvas><script>\n"
            "const PARAMS = {\n"
            f'  TITLE: "{plan["title"]}",\n'
            f'  FPS: {plan["fps"]},\n'
            f'  DURATION_SEC: {plan["duration_sec"]},\n'
            "  SEED: 42,\n"
            '  ACCENT: "#38bdf8"\n'
            "};\n"
            "const canvas = document.getElementById('stage');\n"
            "const ctx = canvas.getContext('2d');\n"
            "function renderFrame(t) {\n"
            "  canvas.width = 640; canvas.height = 360;\n"
            "  ctx.fillStyle = '#0a0f1a'; ctx.fillRect(0, 0, 640, 360);\n"
            "  const angle = t * Math.PI * 2;\n"
            "  ctx.strokeStyle = PARAMS.ACCENT; ctx.lineWidth = 3;\n"
            "  ctx.beginPath(); ctx.arc(320 + Math.cos(angle)*90, 180 + Math.sin(angle)*45, 28, 0, Math.PI*2); ctx.stroke();\n"
            "}\n"
            "window.__renderFrame = renderFrame;\n"
            "renderFrame(0);\n"
            "</script></body></html>\n",
            encoding="utf-8",
        )
        return p

    # python2d
    p = out_dir / "scene_main.py"
    p.write_text(
        '"""Parameterized Python 2D starter scene for nano-code2video."""\n\n'
        "PARAMS = {\n"
        f'    "TITLE": "{plan["title"]}",\n'
        f'    "FPS": {plan["fps"]},\n'
        f'    "DURATION_SEC": {plan["duration_sec"]},\n'
        '    "RESOLUTION": (640, 360),\n'
        '    "SEED": 42,\n'
        '    "BG_COLOR": "#0a0f1a",\n'
        '    "ACCENT": "#38bdf8",\n'
        "}\n\n"
        "def compute_frame_state(t: float, params: dict) -> dict:\n"
        "    import math\n"
        '    return {"t": t, "angle": t * math.tau, "radius": 1.0 + 0.2 * math.sin(t * math.tau)}\n\n'
        'if __name__ == "__main__":\n'
        "    print(compute_frame_state(0.5, PARAMS))\n",
        encoding="utf-8",
    )
    return p


def audit_plan(plan: dict[str, Any], script_path: Path | None = None) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    if plan.get("stack") not in VALID_STACKS:
        errors.append({"code": "INVALID_STACK", "message": f"Stack '{plan.get('stack')}' not in {sorted(VALID_STACKS)}."})
    fps = plan.get("fps", 0)
    dur = plan.get("duration_sec", 0)
    if not isinstance(fps, int) or fps < 12 or fps > 120:
        errors.append({"code": "INVALID_FPS", "message": f"FPS must be an integer between 12 and 120 (got {fps})."})
    if not isinstance(dur, (int, float)) or dur <= 0:
        errors.append({"code": "INVALID_DURATION", "message": f"duration_sec must be > 0 (got {dur})."})

    shots = plan.get("shots", [])
    if not isinstance(shots, list) or not shots:
        errors.append({"code": "NO_SHOTS", "message": "Plan must define at least one shot."})
    else:
        total = 0.0
        seen: set[str] = set()
        for idx, sh in enumerate(shots, start=1):
            sid = str(sh.get("id") or "")
            if not sid or sid in seen:
                errors.append({"code": "SHOT_ID", "message": f"Shot #{idx} has missing or duplicate id '{sid}'."})
            seen.add(sid)
            sd = float(sh.get("duration_sec", 0))
            if sd <= 0:
                errors.append({"code": "SHOT_DURATION", "message": f"Shot '{sid}' duration_sec must be > 0."})
            total += sd
            if not str(sh.get("critic_anchor", "")).strip():
                errors.append({"code": "MISSING_CRITIC_ANCHOR", "message": f"Shot '{sid}' must define a 'critic_anchor' for Visual Critic QA."})
        if isinstance(dur, (int, float)) and abs(total - float(dur)) > 0.25:
            errors.append({"code": "DURATION_MISMATCH", "message": f"Sum of shot durations ({total:.2f}s) != plan duration_sec ({dur:.2f}s)."})

    if script_path is not None:
        if not script_path.is_file():
            errors.append({"code": "MISSING_SCRIPT", "message": f"Scene script not found: {script_path}"})
        else:
            txt = script_path.read_text(encoding="utf-8", errors="replace")
            if "PARAMS" not in txt and "CONFIG" not in txt:
                errors.append({"code": "MISSING_PARAMS_BLOCK", "message": "Scene script must hoist editable constants into a top-level PARAMS or CONFIG block."})
            if re.search(r"(?i)\b(?:api_key|secret_key|password)\s*[:=]\s*['\"][A-Za-z0-9_\-/+=]{16,}['\"]", txt):
                errors.append({"code": "HARDCODED_SECRET", "message": "Hardcoded credential detected in scene script."})

    return {
        "status": "pass" if not errors else "fail",
        "stack": plan.get("stack"),
        "shot_count": len(shots) if isinstance(shots, list) else 0,
        "errors": errors,
    }


def build_contact_sheet(video_path: Path, out_image: Path, cols: int, rows: int) -> dict[str, Any]:
    """Probe rendered video and build a Visual Critic contact sheet via FFmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not video_path.is_file():
        return {"status": "fail", "error": f"Video file not found: {video_path}"}
    if not ffmpeg or not ffprobe:
        return {
            "status": "unavailable",
            "error": "ffmpeg/ffprobe not found on PATH; install ffmpeg to generate contact sheets.",
        }

    probe_cmd = [
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(video_path),
    ]
    pr = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=30, check=False)
    meta: dict[str, Any] = {}
    if pr.returncode == 0:
        try:
            raw = json.loads(pr.stdout)
            vstreams = [s for s in raw.get("streams", []) if s.get("codec_type") == "video"]
            astreams = [s for s in raw.get("streams", []) if s.get("codec_type") == "audio"]
            vs = vstreams[0] if vstreams else {}
            meta = {
                "width": vs.get("width"),
                "height": vs.get("height"),
                "r_frame_rate": vs.get("r_frame_rate"),
                "duration_sec": float(raw.get("format", {}).get("duration", 0) or 0),
                "has_audio": bool(astreams),
            }
        except (ValueError, KeyError, TypeError):
            pass

    total_tiles = max(1, cols * rows)
    dur = max(0.5, float(meta.get("duration_sec") or 4.0))
    sample_fps = max(0.2, total_tiles / dur)
    out_image.parent.mkdir(parents=True, exist_ok=True)
    vf = f"fps={sample_fps:.4f},scale=320:-1,tile={cols}x{rows}"
    ff_cmd = [ffmpeg, "-y", "-i", str(video_path), "-frames:v", "1", "-vf", vf, str(out_image)]
    fr = subprocess.run(ff_cmd, capture_output=True, text=True, timeout=60, check=False)
    if fr.returncode != 0 or not out_image.is_file():
        return {"status": "fail", "error": fr.stderr.strip()[-300:], "metadata": meta}

    return {
        "status": "pass",
        "contact_sheet": str(out_image),
        "grid": f"{cols}x{rows}",
        "metadata": meta,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="code2video_harness.py",
        description="Planner -> Coder -> Visual Critic harness for nano-code2video.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Detect locally installed render tools (ffmpeg, blender, node, python3).")
    p_probe.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_init = sub.add_parser("init", help="Scaffold a render_plan.json and optional parameterized starter scene.")
    p_init.add_argument("plan", help="Output path for render_plan.json.")
    p_init.add_argument("--title", default="Code2Video Scene", help="Video title.")
    p_init.add_argument("--stack", choices=sorted(VALID_STACKS), default="threejs", help="Target render stack.")
    p_init.add_argument("--duration", type=float, default=12.0, help="Total duration in seconds.")
    p_init.add_argument("--fps", type=int, default=30, help="Target frames per second.")
    p_init.add_argument("--scaffold-scene", default=None, help="Optional directory to write a starter parameterized scene file.")

    p_audit = sub.add_parser("audit", help="Audit render_plan.json and optional scene script before rendering.")
    p_audit.add_argument("plan", help="Path to render_plan.json.")
    p_audit.add_argument("--script", default=None, help="Optional scene script path to verify PARAMS block and hygiene.")
    p_audit.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_cs = sub.add_parser("contact-sheet", help="Extract Visual Critic contact sheet and probe video metadata.")
    p_cs.add_argument("video", help="Path to rendered MP4/WebM video.")
    p_cs.add_argument("--output", "-o", required=True, help="Output contact sheet PNG path.")
    p_cs.add_argument("--cols", type=int, default=4, help="Grid columns (default: 4).")
    p_cs.add_argument("--rows", type=int, default=2, help="Grid rows (default: 2).")
    p_cs.add_argument("--json", action="store_true", help="Emit JSON output.")

    args = parser.parse_args(argv)

    if args.cmd == "probe":
        res = probe_environment()
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            avail = [k for k, v in res["tools"].items() if v["available"]]
            print(f"Available tools: {', '.join(avail) or 'none'}")
            print(f"Recommended stacks: {', '.join(res['recommended_stacks']) or 'none'}")
        return 0

    if args.cmd == "init":
        plan = build_plan(args.title, args.stack, args.duration, args.fps)
        out = Path(args.plan)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
        print(f"Initialized {args.stack} render plan -> {out}")
        if args.scaffold_scene:
            sc_path = scaffold_scene_file(plan, Path(args.scaffold_scene))
            print(f"Scaffolded parameterized starter scene -> {sc_path}")
        return 0

    if args.cmd == "audit":
        plan_path = Path(args.plan)
        if not plan_path.is_file():
            print(f"Error: plan not found: {plan_path}", file=sys.stderr)
            return 2
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        report = audit_plan(plan, Path(args.script) if args.script else None)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"Status: {report['status'].upper()} (stack={report['stack']}, shots={report['shot_count']})")
            for err in report["errors"]:
                print(f"  [ERROR] ({err['code']}) {err['message']}")
        return 0 if report["status"] == "pass" else 1

    if args.cmd == "contact-sheet":
        report = build_contact_sheet(Path(args.video), Path(args.output), args.cols, args.rows)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"Contact Sheet: {report['status'].upper()} -> {report.get('contact_sheet') or report.get('error')}")
        return 0 if report["status"] == "pass" else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
