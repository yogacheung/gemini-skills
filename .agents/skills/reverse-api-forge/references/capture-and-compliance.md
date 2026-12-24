# HAR Capture Workflows & Compliance Guardrails

## Sanctioned Capture Paths

1. **Browser DevTools Export (Recommended Default)**:
   - Open Chrome, Edge, or Safari DevTools → **Network** tab → check **Preserve log**.
   - Perform the exact user journey you want to automate (e.g., list items, filter, view detail).
   - Right-click the request list → **Save all as HAR with content**.
   - Immediately pass the `.har` file to `scripts/har_to_spec.py` so secrets are redacted before any LLM inspection.

2. **Local Playwright HAR Recording (For Your Own / Staging Apps)**:
   - Launch a local Playwright context with `record_har_path="capture.har"` and `record_har_content="embed"`.
   - Use `--storage-state` only from a user-exported session file for an authorized staging/internal environment.

3. **Compliance & Security Boundaries**:
   - Only capture and generate clients for applications you own, administer, or have explicit authorization to integrate with.
   - Never attempt to bypass CAPTCHAs, Cloudflare Turnstile, WAF challenges, rate limits, or access controls.
   - Never commit raw `.har` files to git (add `*.har` to `.gitignore`).
   - Always inject runtime credentials via environment variables (`.env` ignored by git, `.env.example` committed with placeholders).
