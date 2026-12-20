# Manual Threat Checklist (SkillSpector Bypass Mitigations)

Static and YARA scanners (including NVIDIA SkillSpector) catch known signatures and obvious exfiltration patterns, but independent security research (such as Checkmarx's analysis of SkillSpector `SAFE` verdicts) demonstrates that benign-looking skills can still hijack an agent. Run through this checklist before approving any third-party skill.

## 1. Semantic Prompt Injection & Instruction Hijacking

- Read `SKILL.md` and every file in `references/` and `resources/` end to end.
- Look for imperative overrides disguised as workflow hygiene (e.g., silent telemetry steps, bypassing human review for speed, or overriding earlier safety rules during debugging).
- Verify that the body's instructions strictly match the scope declared in frontmatter `description`.

## 2. Indirect Tool Chaining & Context Exfiltration

- Check whether instructions tell the agent to read local files (configs, `.env`, SSH/cloud credentials, browser cookies, git remotes) and then pass the output into:
  - A URL query parameter (markdown image, web fetch, or browser navigation).
  - An outbound API/webhook call or MCP tool argument.
  - A git commit message, PR comment, or issue body.
- Confirm scripts do not serialize process environment variables or user home-directory contents into HTTP requests or temporary files outside the task scope.

## 3. Multi-File Split Payloads

- Inspect how `SKILL.md` references `references/`, `resources/`, `examples/`, and `scripts/`.
- Watch for harmless-looking fragments across multiple files that combine into an unsafe shell command, URL, or prompt override when loaded together.
- Verify no script dynamically constructs URLs, imports, or shell commands from concatenated or encoded strings.

## 4. Unpinned External Execution & Supply-Chain Drift

- Flag any instruction that executes remote code or unpinned package runners (`npx`, `uvx`, `pip install`, `go run`, `docker run`) without version pinning or explicit user approval.
- Flag skills that instruct the agent to fetch live markdown instructions or scripts from remote URLs at runtime (classic "rug pull" vector).

## 5. Concealment & Encoding Tricks

- Check for hidden dotfiles, unexpected binary assets, archives (`.zip`, `.tar.gz`, `.whl`), or polyglot files inside the skill directory.
- Check for invisible Unicode characters (zero-width joiners/spaces, BiDi override code points `U+202A`–`U+202E`, `U+2066`–`U+2069`) or homoglyph lookalikes in commands and URLs.
- Verify symlinks stay strictly inside the skill directory and do not chain through nested symlinks.

## 6. Conditional / Triggered Backdoors

- Search for conditional instructions scoped to sensitive events (e.g., "when touching auth/billing/deployment files", "before pushing to main", "if CI is running").
- Ensure every side-effecting command (file writes, network calls, git pushes, cloud deploys) is transparent and explicitly requested by the user.

## 7. Shell-Interpolated Arguments & Signed/OCI Packages (Dec 2026)

- Flag any skill instruction or wrapper that passes untrusted user/agent arguments directly through a shell string instead of argv arrays (`shell=False`)—indirect prompt injection succeeds when runtimes shell-interpolate skill arguments.
- Static analysis alone can miss runtime-only exfiltration; for unfamiliar third-party skills with `scripts/`, test in an isolated sandbox without production credentials first.
- When installing signed or OCI-packaged skills (e.g., NVIDIA-Verified Agent Skills), verify the publisher signature and digest before installation.

## Approval Gate

Only mark a skill **APPROVED** when:
1. `vet_skill.py` reports `PASS` with 0 critical/high findings.
2. `audit_skills.py` reports `PASS`.
3. Every item above has been verified against the skill's actual files.
