# Eval Harness Design Patterns

## 1. `cases.jsonl` Format (One JSON Object Per Line)

```json
{"id": "case-01", "tag": "routing", "input": "Explain how an LRU cache works interactively", "must_contain": ["iso-mechanica"], "must_not_contain": ["Traceback", "Error:"], "regex": "pass|PASS", "json_keys": [], "max_ms": 5000}
```

### Supported Deterministic Assertions
- **`must_contain`**: List of case-insensitive substrings that MUST appear in the output.
- **`must_not_contain`**: List of forbidden substrings (e.g., leaked secrets, stack traces, banned phrasing).
- **`regex`**: Optional regular expression that must match the output.
- **`json_keys`**: If non-empty, parses output as JSON and verifies every required top-level key is present.
- **`max_ms`**: Optional latency ceiling in milliseconds (checked when `latency_ms` is present in the output record).

## 2. `outputs.jsonl` Format

```json
{"id": "case-01", "output": "Used iso-mechanica; audit status PASS.", "latency_ms": 1420}
```

## 3. Golden-PR & Failure-Driven Dataset Rules
1. Every production bug or hallucination fix should add **1 permanent regression case** to `cases.jsonl`.
2. Balance easy smoke cases (`30%`), real multi-step cases (`50%`), and adversarial/negative cases (`20%`, e.g., negative trigger routing or refusal checks).
3. Commit `cases.jsonl` and `baseline_report.json` to Git so every model, prompt, or skill edit is measured against an objective baseline.
