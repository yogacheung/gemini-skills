#!/usr/bin/env python3
"""Deterministic local AI fallback readiness probe (Ollama, LiteLLM, ComfyUI, MLX, Swift)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

CODER_PATTERNS = ("coder", "qwen3.6", "qwen2.5-coder", "deepseek-coder", "codellama", "devstral")
VERIFIER_PATTERNS = ("verifier", "reason", "r1", "gemma4", "gemma3", "qwen3", "llama3")
VISION_PATTERNS = ("vision", "vl", "llava", "gemma4", "gemma3", "minicpm-v")


def http_get_json(url: str, timeout: float = 1.5) -> dict[str, Any] | None:
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if 200 <= resp.status < 300:
                return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
    return None


def list_ollama_models(ollama_url: str) -> list[str]:
    data = http_get_json(f"{ollama_url.rstrip('/')}/api/tags")
    if not data or not isinstance(data.get("models"), list):
        return []
    return [str(m.get("name", "")) for m in data["models"] if m.get("name")]


def _matches_any(model_name: str, patterns: tuple[str, ...]) -> bool:
    low = model_name.lower()
    return any(p in low for p in patterns)


def check_fallbacks(
    ollama_url: str,
    litellm_url: str,
    comfy_url: str,
    agent_dir: str | None = None,
) -> dict[str, Any]:
    ollama_models = list_ollama_models(ollama_url)
    ollama_ps = http_get_json(f"{ollama_url.rstrip('/')}/api/ps")
    litellm_ok = http_get_json(f"{litellm_url.rstrip('/')}/health/liveliness") is not None
    comfy_ok = http_get_json(f"{comfy_url.rstrip('/')}/system_stats") is not None

    agent_workspace_ready = False
    if agent_dir:
        candidate = Path(agent_dir).expanduser()
        agent_workspace_ready = candidate.is_dir()

    has_mlx_lm = False
    try:
        proc = subprocess.run(
            ["python3", "-c", "import mlx_lm"],
            capture_output=True,
            timeout=3,
            check=False,
        )
        has_mlx_lm = proc.returncode == 0
    except OSError:
        has_mlx_lm = False

    return {
        "ollama_online": bool(ollama_models) or (ollama_ps is not None),
        "ollama_models": ollama_models,
        "loaded_models": [m.get("name") for m in (ollama_ps or {}).get("models", []) if isinstance(m, dict)],
        "capabilities": {
            "coder": any(_matches_any(m, CODER_PATTERNS) for m in ollama_models),
            "verifier": any(_matches_any(m, VERIFIER_PATTERNS) for m in ollama_models),
            "vision_qa": any(_matches_any(m, VISION_PATTERNS) for m in ollama_models),
        },
        "litellm_online": litellm_ok,
        "local_image_gen": {
            "comfyui_online": comfy_ok,
            "mflux_installed": shutil.which("mflux-generate") is not None,
            "swiftc_available": shutil.which("swiftc") is not None,
        },
        "mlx_lm_installed": has_mlx_lm,
        "agent_workspace_ready": agent_workspace_ready,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Probe local AI fallback runtimes (Ollama, LiteLLM, ComfyUI, MLX, Swift) for quota-exhaustion handoff."
    )
    parser.add_argument("--ollama-url", default=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"), help="Local Ollama base URL.")
    parser.add_argument("--litellm-url", default=os.getenv("LITELLM_HOST", "http://127.0.0.1:4000"), help="Local LiteLLM base URL.")
    parser.add_argument("--comfy-url", default=os.getenv("COMFYUI_HOST", "http://127.0.0.1:8188"), help="Local ComfyUI base URL.")
    parser.add_argument("--agent-dir", default=os.getenv("LOCAL_AGENT_WORKSPACE"), help="Optional path to a local agent runner workspace.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON output.")
    args = parser.parse_args(argv)

    report = check_fallbacks(args.ollama_url, args.litellm_url, args.comfy_url, args.agent_dir)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Ollama online: {report['ollama_online']} ({len(report['ollama_models'])} models)")
        print(f"Capabilities: {report['capabilities']}")
        print(f"LiteLLM online: {report['litellm_online']}")
        print(f"Local image tools: {report['local_image_gen']}")
        if args.agent_dir:
            print(f"Agent workspace ready: {report['agent_workspace_ready']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
