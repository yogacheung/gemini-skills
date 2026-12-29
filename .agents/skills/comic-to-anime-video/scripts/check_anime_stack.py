#!/usr/bin/env python3
"""Deterministic local readiness probe for the Comic-to-Anime Video pipeline."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import urllib.request
from pathlib import Path
from typing import Any


def _detect_ram_gb() -> float | None:
    try:
        if platform.system() == "Darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=3).strip()
            return round(int(out) / (1024 ** 3), 1)
        if Path("/proc/meminfo").is_file():
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return round(kb / (1024 ** 2), 1)
    except Exception:
        return None
    return None


def _probe_ffmpeg() -> dict[str, Any]:
    ff = shutil.which("ffmpeg")
    fp = shutil.which("ffprobe")
    encoders: list[str] = []
    if ff:
        try:
            proc = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=5, check=False)
            for cand in ("h264_videotoolbox", "h264_nvenc", "libx264"):
                if cand in (proc.stdout or ""):
                    encoders.append(cand)
        except Exception:
            pass
    return {"ffmpeg": bool(ff), "ffprobe": bool(fp), "h264_encoders": encoders}


def _probe_ollama(base_url: str) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=3.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        has_director = any(m.startswith("comic-director") for m in models)
        vision_models = [
            m for m in models
            if any(m.lower().startswith(p) for p in ("comic-director", "vision-qa", "qwen2.5vl", "qwen3-vl", "gemma4", "gemma3", "llava", "minicpm-v"))
        ]
        return {
            "online": True,
            "has_comic_director": has_director,
            "has_vision_qa": bool(vision_models),
            "vision_models": vision_models,
            "total_models": len(models),
        }
    except Exception as exc:
        return {"online": False, "error": str(exc), "vision_models": []}


def _probe_hf_cache() -> dict[str, bool]:
    hub_env = os.getenv("HF_HUB_CACHE")
    hub = Path(hub_env) if hub_env else (Path.home() / ".cache" / "huggingface" / "hub")
    targets = {
        "animagine_xl_4": "models--cagliostrolab--animagine-xl-4.0",
        "controlnet_canny_sdxl": "models--diffusers--controlnet-canny-sdxl-1.0",
        "wan22_ti2v_5b": "models--Wan-AI--Wan2.2-TI2V-5B-Diffusers",
        "ltx_video_095": "models--Lightricks--LTX-Video-0.9.5",
        "ltx_video_base": "models--Lightricks--LTX-Video",
    }
    return {key: (hub / folder).is_dir() for key, folder in targets.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Probe local FFmpeg, Ollama vision/director agents, and cached diffusion weights for Comic-to-Anime video generation."
    )
    parser.add_argument("--ollama-url", default=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"))
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    args = parser.parse_args(argv)

    ram_gb = _detect_ram_gb()
    report = {
        "platform": platform.system(),
        "ram_gb": ram_gb,
        "recommended_max_loaded_models": 1 if (ram_gb is None or ram_gb <= 36) else 2,
        "ffmpeg": _probe_ffmpeg(),
        "ollama": _probe_ollama(args.ollama_url),
        "hf_cached_models": _probe_hf_cache(),
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Platform: {report['platform']} | RAM: {ram_gb} GB | max_loaded_models={report['recommended_max_loaded_models']}")
        print(f"FFmpeg: {report['ffmpeg']}")
        print(f"Ollama: {report['ollama']}")
        print(f"Cached HF models: {report['hf_cached_models']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
