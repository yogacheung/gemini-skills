---
name: eval-harness-forge
description: Builds local evaluation harnesses (JSONL golden datasets, deterministic assertions, baseline-vs-candidate regression gating) and continuous Self-Evaluation / Reflexion lesson ledgers (5-axis post-task scoring, mistake-to-rule proposals, regression export). Don't use for unit test bug fixes (use gemini-strict-exec) or headless browser E2E checks (use playwright-local-verify).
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

### Step 5: Continuous Self-Evaluation & Reflexion Loop (`reflexion_ledger.py`)
After user corrections, repeated failures, or complex workflows, capture structured lessons and run a 5-axis self-evaluation (`verification`, `minimal_diff`, `efficiency`, `safety`, `alignment` from `1–5`):
```bash
python3 scripts/reflexion_ledger.py log-lesson .agents/lessons.jsonl --trigger "Python package install" --mistake "Ran pip directly" --root-cause "System Python is externally managed" --rule "Use uv or project .venv" --json
python3 scripts/reflexion_ledger.py self-eval .agents/lessons.jsonl --task "API auth fix" --verification 5 --minimal-diff 5 --efficiency 4 --safety 5 --alignment 5 --json
python3 scripts/reflexion_ledger.py propose-rules .agents/lessons.jsonl --min-hits 2 --json
python3 scripts/reflexion_ledger.py export-to-eval .agents/lessons.jsonl --out evals/reflexion_cases.jsonl --json
```
- **Human-Gated Graduation**: Always present proposed rules from `propose-rules` to the user for explicit approval before editing `AGENTS.md`, `GEMINI.md`, or a target `SKILL.md`.
- Export logged lessons to `evals/reflexion_cases.jsonl` and run `run_eval.py score` to prove mistakes stop recurring.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "I tested 2 prompts manually and the answers looked great." | Manual spot checks miss silent regressions on edge cases; run the full JSONL golden suite and cite pass rate. |
| "Skip baseline comparison; the candidate score looks high." | A 92% candidate can still regress 3 critical cases that passed at 90%; always run `compare --fail-on-regression`. |
| "Use vague subjective criteria instead of deterministic checks." | Always combine deterministic assertions (`json_keys`, `must_not_contain`, `regex`, `max_ms`) before adding LLM-as-judge rubrics. |
