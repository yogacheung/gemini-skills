---
name: google-cloud-adk-ops
description: Guides Google Agent Development Kit (ADK) agent scaffolding, Gemini API Context Caching and Batch API workflows, Cloud Run and Firebase pre-deploy verification checks, and Gemini-to-local-Ollama fallback routing. Don't use for AWS, Azure, Terraform infrastructure provisioning, or unrelated frontend styling.
---

# Google Cloud, ADK & Gemini Hybrid Ops

Use this skill for Google-native AI engineering workflows: scaffolding `google-adk` agents, reducing Gemini API token costs with Context Caching and Batch jobs, verifying Cloud Run / Firebase deployments before shipping, and configuring resilient Gemini + local Ollama fallback routing.

## 1. Google ADK Agent Scaffolding

1. Create a minimal ADK agent package with explicit tool schemas and bounded instructions:
   ```bash
   adk create my_agent
   adk run my_agent
   adk web
   ```
2. Keep tool functions typed (PEP 484 type hints + clear docstrings) because ADK derives JSON tool schemas directly from Python signatures.
3. Separate deterministic tool modules (`tools.py`) from agent orchestration (`agent.py`) so tools can be unit-tested without live LLM calls.

## 2. Gemini Context Caching & Batch API

- **Context Caching** (`google-genai`): Cache large, reused system instructions, codebases, or reference corpora (`>= 32K` tokens) with an explicit `ttl` (e.g., `"3600s"`) instead of re-sending them on every turn.
- **Batch API**: Route offline evaluations, bulk document classification, or nightly summarizations through `client.batches.create(...)` for asynchronous, lower-cost execution rather than serial real-time loops.
- See verified `google-genai` code patterns in [references/adk-and-fallback-patterns.md](references/adk-and-fallback-patterns.md).

## 3. Cloud Run & Firebase Pre-Deploy Gate

Always run read-only pre-flight checks before deploying:

1. Confirm active project and region:
   ```bash
   gcloud config get-value project
   gcloud config get-value run/region
   ```
2. Confirm container builds and passes health/unit tests locally before `gcloud run deploy`.
3. Verify secrets are bound via Secret Manager (`--set-secrets`) rather than plaintext env vars or committed `.env` files.
4. For Firebase, preview with emulators (`firebase emulators:start`) and confirm `firebase.json` target rules before `firebase deploy --only hosting,functions`.
5. Require explicit user confirmation before executing any production deploy command.

## 4. Gemini Pro + Local Ollama Fallback Routing

- Route complex reasoning or long-context synthesis to Gemini (`gemini-2.5-pro` / `gemini-2.5-flash`).
- Fall back to local Ollama (`http://127.0.0.1:11434/api/generate`, e.g., `qwen2.5-coder:7b`) on quota exhaustion (`429`), offline/air-gapped work, or privacy-sensitive local triage.
- Use the reference router template in [references/adk-and-fallback-patterns.md](references/adk-and-fallback-patterns.md) with explicit timeouts and structured error logging.
