---
name: local-ai-quota-fallback
description: Guides project-agnostic operational fallback to local models (Ollama coding, review, and vision QA plus local media generation) inside isolated branches when cloud LLM or image APIs hit HTTP 429/503 limits or offline mode is required. Don't use for Google ADK SDK router code (use google-cloud-adk-ops) or skill security vetting (use skill-vetter).
---

# Local AI Quota Fallback

Operational runbook for keeping any software, data, or creative repository moving offline at `$0/token` when cloud LLM or image APIs hit rate/quota limits (`HTTP 429`, `HTTP 503`).

## 1. Probe Local Runtimes

Detect available local LLM, vision, gateway, and image-generation tools before routing tasks:

```bash
python3 .agents/skills/local-ai-quota-fallback/scripts/check_local_fallbacks.py --json
```

## 2. Role-Based Fallback Routing

| Exhausted Capability | Local Role | Runtime Pattern | Workflow |
| :--- | :--- | :--- | :--- |
| **Implementation / Refactoring** | Local Coder | Largest coding LLM via Ollama or LiteLLM | Claim atomic task in isolated branch/worktree; apply minimal diff; run native tests and syntax checks. |
| **Code Review / Audit** | Local Verifier | Mid-size reasoning LLM (read-only) | Review `git diff` against acceptance criteria and security checks; output `APPROVED` or `CHANGES_REQUESTED`. |
| **Visual / UI / Asset QA** | Local Vision QA | Local VLM via Ollama `/api/chat` (`images`) | Inspect offscreen screenshot or contact sheet for layout, contrast, clipping, z-order, and asset consistency. |
| **Image / Media Generation** | Local Generator or Asset Reuse | Local diffusion (ComfyUI / `mflux` / `diffusers`), open-licensed assets, or sub-sprite extraction | Ground in references and generate/extract matching assets; verify with Local Vision QA before merging. |

## 3. Execution & Escalation Discipline

- **Memory Tiering:** Check host RAM/VRAM first. Enforce `max_loaded_models=1` on <= 32 GB hosts and unload resident models (`keep_alive: 0`) before switching roles or running local training.
- **Branch Isolation:** Never commit directly to `main` from a local worker; require an isolated branch/worktree plus the repo's own test, build, or lint gate.
- **3-Retry Circuit Breaker:** Stop after 3 failed verification attempts (no silent paid-API fallback) and emit a concise escalation note with failing output, root-cause hypothesis, and diff stat.
- **Reusable Improvement Loop:** Capture only **generalizable workflow lessons** (scrubbing secrets and machine-specific paths) when updating skills, role Modelfiles, or filtered SFT/LoRA datasets.

## Verification Gate

- Report probed runtime availability via `check_local_fallbacks.py --json`.
- Run the repository's native test/build/lint suite and report exact pass counts.
- Clearly distinguish tasks completed locally from any tasks escalated after 3 retries.
