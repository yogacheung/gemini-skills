---
name: eval-harness-forge
description: Builds local, repository-specific evaluation harnesses for prompts, AI agents, RAG pipelines, and golden-case regression suites using JSONL datasets, deterministic schema/regex/latency assertions, and baseline-vs-candidate diff gating. Don't use for unit test bug fixes (use gemini-strict-exec) or headless browser E2E checks (use playwright-local-verify).
---

# Eval Harness Forge

Create deterministic, version-controlled **evaluation suites** for prompts, agent workflows, skills, and RAG/API pipelines—replacing ad-hoc "looks good to me" spot checks with repeatable golden-case scoring and baseline-vs-candidate regression gates.

## When to Use
- Testing prompt, model, or skill changes against a golden set of real inputs before merging.
- Scoring agent or API outputs across multiple axes (exact/substring match, regex, JSON schema keys, forbidden strings, max latency).
- Detecting regressions by comparing `baseline_results.json` against `candidate_results.json` in CI or locally.

## When Not to Use
- Standard single-function unit tests -> use `gemini-strict-exec`.
- Headless browser UI layout/console checks -> use `playwright-local-verify`.

## Workflow

### Step 1: Scaffold a Golden Dataset (`cases.jsonl`)
Initialize a starter JSONL evaluation suite tailored to your target (`prompt`, `agent`, or `api`):
```bash
python3 scripts/run_eval.py init evals/cases.jsonl --preset agent
```
Add real failure cases from past bugs, merged PRs, or user transcripts (see [references/eval-design-patterns.md](references/eval-design-patterns.md)).

### Step 2: Audit Dataset Hygiene
Ensure every case has a unique `id`, non-empty `input`, and at least one objective assertion (`must_contain`, `must_not_contain`, `regex`, `json_keys`, `max_ms`):
```bash
python3 scripts/run_eval.py audit evals/cases.jsonl --json
```

### Step 3: Execute & Score Against Actual Outputs
Evaluate a JSONL/JSON outputs file (mapping `case_id -> output` + optional `latency_ms`) and write a scored report:
```bash
python3 scripts/run_eval.py score evals/cases.jsonl --outputs evals/candidate_outputs.jsonl --out evals/candidate_report.json --min-pass-rate 0.90 --json
```

### Step 4: Compare Baseline vs. Candidate (Evidence Gate)
Gate merges on zero regressions:
```bash
python3 scripts/run_eval.py compare evals/baseline_report.json evals/candidate_report.json --fail-on-regression --json
```
Report exact pass rate, pass-rate delta, newly failed case IDs, and exit code `0` before approving changes.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "I tested 2 prompts manually and the answers looked great." | Manual spot checks miss silent regressions on edge cases; run the full JSONL golden suite and cite pass rate. |
| "Skip baseline comparison; the candidate score looks high." | A 92% candidate can still regress 3 critical cases that passed at 90%; always run `compare --fail-on-regression`. |
| "Use vague subjective criteria instead of deterministic checks." | Always combine deterministic assertions (`json_keys`, `must_not_contain`, `regex`, `max_ms`) before adding LLM-as-judge rubrics. |
