#!/usr/bin/env python3
"""Deterministic Agent Sprite Forge CLI: master-still manifest, QC audit, and Godot/Phaser/Tiled export."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


def next_pow2(n: int) -> int:
    return 1 if n <= 1 else 2 ** math.ceil(math.log2(n))


def build_manifest(character: str, actions: list[str], frame_size: int) -> dict[str, Any]:
    slug = re.sub(r"[^a-z0-9]+", "_", character.lower()).strip("_") or "hero"
    default_frames = {"idle": 4, "walk": 6, "run": 6, "attack": 4, "jump": 3, "hurt": 2}
    action_entries = []
    row = 0
    for act in actions:
        a = act.strip().lower()
        if not a:
            continue
        fcount = default_frames.get(a, 4)
        action_entries.append({
            "name": a,
            "row": row,
            "frames": fcount,
            "fps": 8 if a == "idle" else 12,
            "loop": a not in ("attack", "hurt", "death"),
            "hit_frame": 2 if a == "attack" else None,
        })
        row += 1
    return {
        "schema_version": "1.0",
        "character": character,
        "slug": slug,
        "master_still": f"assets/{slug}_master.png",
        "sheet_image": f"assets/{slug}_sheet.png",
        "frame_width": frame_size,
        "frame_height": frame_size,
        "palette_lock": ["#0f172a", "#38bdf8", "#f59e0b", "#f8fafc"],
        "anchors": {
            "pivot": [frame_size // 2, frame_size - 4],
            "muzzle_or_hand": [int(frame_size * 0.78), int(frame_size * 0.48)],
            "hurtbox": [int(frame_size * 0.25), int(frame_size * 0.18), int(frame_size * 0.50), int(frame_size * 0.76)],
        },
        "actions": action_entries,
    }


def audit_manifest(m: dict[str, Any]) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    fw = m.get("frame_width", 0)
    fh = m.get("frame_height", 0)
    if not isinstance(fw, int) or fw < 8 or not isinstance(fh, int) or fh < 8:
        errors.append({"code": "FRAME_DIM", "message": f"frame_width/frame_height must be integers >= 8 (got {fw}x{fh})."})
    if not str(m.get("master_still", "")).strip():
        errors.append({"code": "MISSING_MASTER_STILL", "message": "Manifest must lock a 'master_still' reference path before action synthesis."})
    if not m.get("palette_lock"):
        errors.append({"code": "NO_PALETTE_LOCK", "message": "Manifest should define 'palette_lock' hex tokens for color consistency."})

    anchors = m.get("anchors", {})
    pivot = anchors.get("pivot")
    if not isinstance(pivot, list) or len(pivot) != 2:
        errors.append({"code": "ANCHOR_PIVOT", "message": "anchors.pivot must be [x, y] in pixel coordinates."})
    elif isinstance(fw, int) and isinstance(fh, int):
        if not (0 <= pivot[0] <= fw and 0 <= pivot[1] <= fh):
            errors.append({"code": "ANCHOR_BOUNDS", "message": f"anchors.pivot {pivot} lies outside frame {fw}x{fh}."})

    actions = m.get("actions", [])
    max_cols = 0
    seen: set[str] = set()
    if not isinstance(actions, list) or not actions:
        errors.append({"code": "NO_ACTIONS", "message": "Manifest must define at least one animation action."})
    else:
        for idx, act in enumerate(actions, start=1):
            name = str(act.get("name") or "")
            if not name or name in seen:
                errors.append({"code": "ACTION_NAME", "message": f"Action #{idx} has missing or duplicate name '{name}'."})
            seen.add(name)
            fc = int(act.get("frames", 0))
            fps = int(act.get("fps", 0))
            if fc < 1:
                errors.append({"code": "ACTION_FRAMES", "message": f"Action '{name}' must have frames >= 1."})
            if fps < 1 or fps > 60:
                errors.append({"code": "ACTION_FPS", "message": f"Action '{name}' fps must be 1..60 (got {fps})."})
            max_cols = max(max_cols, fc)

    sheet_w = max_cols * (fw if isinstance(fw, int) else 0)
    sheet_h = len(actions) * (fh if isinstance(fh, int) else 0)
    return {
        "status": "pass" if not errors else "fail",
        "character": m.get("character"),
        "action_count": len(actions) if isinstance(actions, list) else 0,
        "sheet_px": [sheet_w, sheet_h],
        "recommended_pow2_atlas": [next_pow2(sheet_w), next_pow2(sheet_h)] if sheet_w and sheet_h else [0, 0],
        "errors": errors,
    }


def export_phaser_atlas(m: dict[str, Any], out_dir: Path) -> Path:
    fw, fh = int(m["frame_width"]), int(m["frame_height"])
    frames: dict[str, Any] = {}
    anims: dict[str, list[str]] = {}
    for act in m.get("actions", []):
        row = int(act.get("row", 0))
        names: list[str] = []
        for i in range(int(act["frames"])):
            fname = f"{m['slug']}_{act['name']}_{i:02d}"
            names.append(fname)
            frames[fname] = {
                "frame": {"x": i * fw, "y": row * fh, "w": fw, "h": fh},
                "sourceSize": {"w": fw, "h": fh},
                "spriteSourceSize": {"x": 0, "y": 0, "w": fw, "h": fh},
            }
        anims[act["name"]] = names
    payload = {
        "frames": frames,
        "animations": anims,
        "meta": {
            "app": "agent-sprite-forge",
            "image": Path(m["sheet_image"]).name,
            "format": "RGBA8888",
            "anchors": m.get("anchors", {}),
            "palette_lock": m.get("palette_lock", []),
        },
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{m['slug']}_atlas.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def export_godot_tres(m: dict[str, Any], out_dir: Path) -> Path:
    fw, fh = int(m["frame_width"]), int(m["frame_height"])
    lines = [
        '[gd_resource type="SpriteFrames" load_steps=2 format=3]',
        f'[ext_resource type="Texture2D" path="res://{m["sheet_image"]}" id="1_sheet"]',
        "",
    ]
    sub_idx = 1
    anim_blocks: list[str] = []
    for act in m.get("actions", []):
        row = int(act.get("row", 0))
        frame_refs: list[str] = []
        for i in range(int(act["frames"])):
            sid = f"AtlasTexture_{sub_idx}"
            lines.append(f'[sub_resource type="AtlasTexture" id="{sid}"]')
            lines.append('atlas = ExtResource("1_sheet")')
            lines.append(f"region = Rect2({i * fw}, {row * fh}, {fw}, {fh})")
            lines.append("")
            frame_refs.append(f'{{"duration": 1.0, "texture": SubResource("{sid}")}}')
            sub_idx += 1
        loop_str = "true" if act.get("loop", True) else "false"
        anim_blocks.append(
            f'{{"frames": [{", ".join(frame_refs)}], "loop": {loop_str}, "name": &"{act["name"]}", "speed": {float(act.get("fps", 10)):.1f}}}'
        )
    lines.append("[resource]")
    lines.append(f"animations = [{', '.join(anim_blocks)}]")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{m['slug']}_frames.tres"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def export_tiled_tsx(m: dict[str, Any], out_dir: Path) -> Path:
    fw, fh = int(m["frame_width"]), int(m["frame_height"])
    max_cols = max((int(a["frames"]) for a in m.get("actions", [])), default=1)
    rows = max(1, len(m.get("actions", [])))
    tilecount = max_cols * rows
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<tileset version="1.10" name="{m["slug"]}" tilewidth="{fw}" tileheight="{fh}" '
        f'tilecount="{tilecount}" columns="{max_cols}">\n'
        f'  <image source="{Path(m["sheet_image"]).name}" width="{max_cols * fw}" height="{rows * fh}"/>\n'
        "</tileset>\n"
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{m['slug']}.tsx"
    out.write_text(xml, encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sprite_forge.py",
        description="Agent Sprite Forge CLI: master-still manifest, QC audit, and Godot/Phaser/Tiled export.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold a master-still & action sprite-sheet manifest JSON.")
    p_init.add_argument("manifest", help="Output JSON path.")
    p_init.add_argument("--character", default="Hero", help="Character or prop name.")
    p_init.add_argument("--actions", nargs="+", default=["idle", "walk", "run", "attack", "jump", "hurt"])
    p_init.add_argument("--frame-size", type=int, default=64, help="Square frame size in px (default: 64).")

    p_audit = sub.add_parser("audit", help="Audit sprite manifest for master-still lock, anchors, and frame integrity.")
    p_audit.add_argument("manifest", help="Path to manifest JSON.")
    p_audit.add_argument("--json", action="store_true")

    p_exp = sub.add_parser("export", help="Export engine-ready sprite atlas metadata (phaser, godot, tiled).")
    p_exp.add_argument("manifest", help="Path to manifest JSON.")
    p_exp.add_argument("--format", choices=["phaser", "godot", "tiled", "all"], default="all")
    p_exp.add_argument("--out-dir", required=True, help="Output directory for exported files.")

    args = parser.parse_args(argv)

    if args.cmd == "init":
        data = build_manifest(args.character, args.actions, args.frame_size)
        out = Path(args.manifest)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"Initialized sprite manifest ({len(data['actions'])} actions) -> {out}")
        return 0

    m_path = Path(args.manifest)
    if not m_path.is_file():
        print(f"Error: manifest not found: {m_path}", file=sys.stderr)
        return 2
    manifest = json.loads(m_path.read_text(encoding="utf-8"))

    if args.cmd == "audit":
        rep = audit_manifest(manifest)
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            print(f"Sprite Audit: {rep['status'].upper()} (actions={rep['action_count']}, sheet={rep['sheet_px'][0]}x{rep['sheet_px'][1]}px)")
            for e in rep["errors"]:
                print(f"  [ERROR] ({e['code']}) {e['message']}")
        return 0 if rep["status"] == "pass" else 1

    if args.cmd == "export":
        rep = audit_manifest(manifest)
        if rep["status"] != "pass":
            print("Audit failed; fix manifest before exporting.", file=sys.stderr)
            return 1
        out_dir = Path(args.out_dir)
        fmts = ["phaser", "godot", "tiled"] if args.format == "all" else [args.format]
        written = []
        if "phaser" in fmts:
            written.append(str(export_phaser_atlas(manifest, out_dir)))
        if "godot" in fmts:
            written.append(str(export_godot_tres(manifest, out_dir)))
        if "tiled" in fmts:
            written.append(str(export_tiled_tsx(manifest, out_dir)))
        print(f"Exported: {', '.join(written)}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
