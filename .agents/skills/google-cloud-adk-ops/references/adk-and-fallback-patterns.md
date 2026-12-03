# Google ADK, Gemini Caching/Batch & Ollama Fallback Patterns

Verified reference patterns for `google-adk`, `google-genai`, Cloud Run/Firebase pre-deploy checks, and local Ollama fallback.

## 1. Minimal Google ADK Agent (`agent.py`)

```python
from google.adk.agents import Agent


def lookup_service_status(service_name: str) -> dict[str, str]:
    """Return the health status for a named internal service."""
    return {"service": service_name, "status": "healthy"}


root_agent = Agent(
    name="ops_assistant",
    model="gemini-2.5-flash",
    description="Checks service health and summarizes operational state.",
    instruction="Use lookup_service_status before answering service status questions.",
    tools=[lookup_service_status],
)
```

## 2. Gemini Context Caching (`google-genai`)

```python
from google import genai
from google.genai import types


def create_repo_cache(corpus_text: str, model: str = "gemini-2.5-flash") -> str:
    """Create a 1-hour Gemini context cache and return its resource name."""
    client = genai.Client()
    cache = client.caches.create(
        model=model,
        config=types.CreateCachedContentConfig(
            display_name="repo-reference-cache",
            system_instruction="Answer strictly from the cached technical corpus.",
            contents=[corpus_text],
            ttl="3600s",
        ),
    )
    return cache.name
```

## 3. Gemini Batch API Submission (`google-genai`)

```python
from google import genai


def submit_batch_job(jsonl_input_uri: str, model: str = "gemini-2.5-flash") -> str:
    """Submit an asynchronous Gemini Batch job from a GCS or Files API JSONL source."""
    client = genai.Client()
    job = client.batches.create(
        model=model,
        src=jsonl_input_uri,
        config={"display_name": "offline-eval-batch"},
    )
    return job.name
```

## 4. Gemini + Local Ollama Fallback Router

```python
import json
import urllib.request
from google import genai
from google.genai import errors as genai_errors


def call_local_ollama(
    prompt: str,
    model: str = "qwen2.5-coder:7b",
    url: str = "http://127.0.0.1:11434/api/generate",
    timeout_s: int = 60,
) -> str:
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8")).get("response", "").strip()


def generate_with_fallback(prompt: str, primary_model: str = "gemini-2.5-pro") -> tuple[str, str]:
    """Call Gemini first; fall back to local Ollama on quota (429) or transient 5xx."""
    try:
        client = genai.Client()
        resp = client.models.generate_content(model=primary_model, contents=prompt)
        return primary_model, (resp.text or "").strip()
    except genai_errors.APIError as exc:
        if getattr(exc, "code", None) in (429, 500, 503):
            return "ollama:qwen2.5-coder:7b", call_local_ollama(prompt)
        raise
```

## 5. Cloud Run & Firebase Pre-Deploy Checklist

```bash
# 1. Verify active GCP project and Cloud Run region
gcloud config get-value project
gcloud config get-value run/region

# 2. Validate existing Cloud Run service configuration (read-only)
gcloud run services describe <service-name> --region <region> --format="yaml(spec.template.spec.containers)"

# 3. Validate Firebase project alias before deploying
firebase use
```
