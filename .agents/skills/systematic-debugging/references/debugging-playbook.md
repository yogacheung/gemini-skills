# Systematic Debugging Playbook

Reference checklist for isolating root causes without shotgun-editing.

## 1. Failure-Mode Isolation Matrix

| Symptom Class | First Isolation Step | What to Avoid |
| :--- | :--- | :--- |
| Deterministic logic error | Minimize input payload to 1 failing unit test | Editing multiple modules at once |
| Regression after recent change | `git log -n 10 --oneline -- <path>` or `git bisect` | Rewriting the feature from scratch |
| Flaky / race condition | Run test in loop (`for i in {1..20}`), check shared mutable state & clocks | Adding arbitrary `sleep()` calls |
| Integration / I/O failure | Log exact request/response status, payload, and timeout at boundary | Catching and swallowing broad exceptions |
| Environment-only failure | Compare runtime versions, feature flags, and working directory | Assuming local pass means prod pass |

## 2. Automated `git bisect` Template

```bash
# Start bisect between broken HEAD and last known-good commit/tag
git bisect start HEAD <good-commit-or-tag>

# Run a deterministic script that exits 0 on pass, 1 on fail, 125 on unbuildable commit
git bisect run pytest tests/test_regression.py

# Always clean up bisect state afterward
git bisect reset
```

## 3. Root-Cause Verification Checklist

- [ ] Minimal reproduction failed **before** the fix for the exact reported reason.
- [ ] Root cause was traced to a specific line/invariant rather than a downstream symptom.
- [ ] Fix is minimal and does not suppress errors or weaken existing assertions.
- [ ] Automated regression test passes after the fix alongside existing tests.
- [ ] Temporary debug prints and scratch scripts were removed before finishing.
