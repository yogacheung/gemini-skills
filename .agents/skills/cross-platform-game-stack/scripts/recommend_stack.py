#!/usr/bin/env python3
"""Deterministic cross-platform game engine & framework recommender."""

import argparse
import json
import sys

STACKS = [
    {
        "name": "Vanilla HTML5 Canvas + ES6",
        "platforms": ["web"],
        "dimensions": ["2d"],
        "languages": ["js", "ts"],
        "strengths": "Zero-build instant browser load, full render/VFX control, tiny bundle",
        "pair_skills": ["web-game-workflow", "arena-shooter-craft"],
    },
    {
        "name": "Phaser 3",
        "platforms": ["web", "mobile"],
        "dimensions": ["2d"],
        "languages": ["ts", "js"],
        "strengths": "Rich 2D web framework with built-in Arcade/Matter physics, tilemaps, and scenes",
        "pair_skills": ["web-game-workflow"],
    },
    {
        "name": "PixiJS",
        "platforms": ["web"],
        "dimensions": ["2d"],
        "languages": ["ts", "js"],
        "strengths": "High-throughput WebGL/WebGPU 2D sprite rendering for custom engines",
        "pair_skills": ["web-game-workflow"],
    },
    {
        "name": "Three.js / Babylon.js",
        "platforms": ["web"],
        "dimensions": ["3d"],
        "languages": ["ts", "js"],
        "strengths": "Browser-native 3D WebGL/WebGPU games with Rapier/Cannon physics",
        "pair_skills": ["web-game-workflow"],
    },
    {
        "name": "Godot 4",
        "platforms": ["windows", "mac", "mobile", "web", "python"],
        "dimensions": ["2d", "3d"],
        "languages": ["gdscript", "csharp", "python"],
        "strengths": "MIT open-source visual editor, Python-like GDScript, clean multi-platform export",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "Unity",
        "platforms": ["mobile", "windows", "mac", "web"],
        "dimensions": ["2d", "3d"],
        "languages": ["csharp"],
        "strengths": "Industry-standard mobile/PC 2D & 3D engine with mature SDK and plugin ecosystem",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "Unreal Engine 5",
        "platforms": ["windows", "mac"],
        "dimensions": ["3d"],
        "languages": ["cpp", "blueprints"],
        "strengths": "High-fidelity 3D visuals (Nanite/Lumen) for demanding desktop/console games",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "Apple SpriteKit + SwiftUI",
        "platforms": ["mobile", "mac"],
        "dimensions": ["2d"],
        "languages": ["swift"],
        "strengths": "Native 60 FPS iOS/iPadOS/macOS 2D engine with zero dependencies, CoreHaptics, and safe-area SwiftUI HUD",
        "pair_skills": ["arena-shooter-craft", "game-design-studio"],
    },
    {
        "name": "Flutter + Flame",
        "platforms": ["mobile", "web", "mac", "windows"],
        "dimensions": ["2d"],
        "languages": ["dart"],
        "strengths": "Mobile-first 2D component engine with native Flutter HUD and menu overlays",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "pygame-ce (Community Edition)",
        "platforms": ["python", "windows", "mac", "web"],
        "dimensions": ["2d"],
        "languages": ["python"],
        "strengths": "Active Python 2D library ideal for jams, retro games, and pygbag WASM export",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "Python Arcade",
        "platforms": ["python", "windows", "mac"],
        "dimensions": ["2d"],
        "languages": ["python"],
        "strengths": "GPU-accelerated OpenGL 2D Python framework with clean OOP sprite batching",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "Ursina Engine",
        "platforms": ["python", "windows", "mac"],
        "dimensions": ["3d", "2d"],
        "languages": ["python"],
        "strengths": "Rapid Python 3D prototyping on Panda3D with minimal boilerplate",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "Bevy",
        "platforms": ["windows", "mac", "web"],
        "dimensions": ["2d", "3d"],
        "languages": ["rust"],
        "strengths": "Data-driven Rust ECS engine for high-performance desktop and WASM games",
        "pair_skills": ["game-design-studio"],
    },
    {
        "name": "LÖVE (Love2D)",
        "platforms": ["windows", "mac", "mobile"],
        "dimensions": ["2d"],
        "languages": ["lua"],
        "strengths": "Fast, minimal Lua 2D framework great for roguelikes and indie desktop games",
        "pair_skills": ["game-design-studio"],
    },
]


def score_stack(stack: dict, platforms: list[str], dimension: str, language: str | None) -> int:
    score = 0
    for plat in platforms:
        if plat in stack["platforms"]:
            score += 3 if stack["platforms"][0] == plat else 2
    if dimension in stack["dimensions"]:
        score += 3
    else:
        return 0
    if language:
        if language in stack["languages"]:
            score += 4
    return score


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recommend game engines and frameworks by target platform, dimension, and language."
    )
    parser.add_argument(
        "--platform",
        nargs="+",
        required=True,
        choices=["web", "mobile", "windows", "mac", "python"],
        help="One or more target platforms.",
    )
    parser.add_argument(
        "--dimension",
        default="2d",
        choices=["2d", "3d"],
        help="Target game dimension (default: 2d).",
    )
    parser.add_argument(
        "--language",
        default=None,
        choices=["js", "ts", "python", "gdscript", "csharp", "cpp", "dart", "rust", "lua", "swift"],
        help="Optional preferred programming language.",
    )
    parser.add_argument("--top", type=int, default=4, help="Max recommendations to return (default: 4).")
    parser.add_argument("--json", action="store_true", help="Output structured JSON.")
    args = parser.parse_args()

    ranked = []
    for s in STACKS:
        sc = score_stack(s, args.platform, args.dimension, args.language)
        if sc > 0:
            ranked.append({**s, "score": sc})

    ranked.sort(key=lambda item: (-item["score"], item["name"]))
    results = ranked[: max(1, args.top)]

    if args.json:
        print(json.dumps({
            "query": {
                "platforms": args.platform,
                "dimension": args.dimension,
                "language": args.language,
            },
            "recommendations": results,
        }, indent=2))
    else:
        print(f"Top {len(results)} stacks for platforms={args.platform}, dimension={args.dimension}:")
        for idx, r in enumerate(results, 1):
            print(f"{idx}. {r['name']} (score={r['score']}) — {r['strengths']}")
            print(f"   Platforms: {', '.join(r['platforms'])} | Languages: {', '.join(r['languages'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
