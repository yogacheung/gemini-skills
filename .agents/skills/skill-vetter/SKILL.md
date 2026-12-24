---
name: skill-vetter
description: Security-vets AI agent skills and plugins before installation or git push by checking for virus/malware files (disguised executables, macro/dropper extensions, double-extension spoofing, EICAR, optional ClamAV), hidden dotfiles, escaping symlinks, unsafe shell or credential patterns, NVIDIA SkillSpector findings, and concrete per-finding remediation fixes (--fix-safe). Don't use for general application code SAST; use only for vetting AI agent skills and plugins.
---

# Skill Vetter

Use this skill to perform a layered security and supply-chain audit of any Agent Skill directory before installing it into `.agents/skills/` or a global Antigravity skills directory, or before pushing skills to Git.

## Why Layered Vetting Matters

Static scanners alone can miss semantic prompt injection, indirect tool-chaining exfiltration, or multi-file split payloads. Combine deterministic local checks, NVIDIA SkillSpector static/YARA scanning, local LLM semantic review, and the manual checklist in [references/threat-checklist.md](references/threat-checklist.md).

## Running the Automated Vetter

Scan a single skill:

```bash
python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/<skill-name>
```

Scan an entire skills directory recursively with JSON output:

```bash
python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/ --recursive --json
```

Include local Ollama (`qwen2.5-coder:7b`) semantic intent-vs-description review:

```bash
python3 .agents/skills/skill-vetter/scripts/vet_skill.py .agents/skills/ --recursive --with-ollama
```

Run `--help` to view all options (`--skip-skillspector`, `--skip-clamav`, `--fix-safe`, `--ollama-model`, `--ollama-url`, `--json`, `--recursive`).

## Automated Checks Performed

1. **Virus, Malware & Filesystem Hygiene**:
   - Flags dangerous executable/dropper/macro extensions (`.exe`, `.dll`, `.scr`, `.bat`, `.vbs`, `.hta`, `.msi`, `.docm`, `.xlsm`, `.jar`, `.dmg`, `.pkg`) and double-extension masquerading (e.g., `diagram.png.sh`, `report.pdf.exe`).
   - Detects disguised executable/macro magic headers (`ELF`, `Mach-O`, `PE/MZ`, `WebAssembly`, `OLE Macro`) even under benign extensions, plus standard EICAR test signatures.
   - Automatically runs local `clamscan` (ClamAV) when installed on `PATH` (or reports `clamav=NOT_INSTALLED`).
   - Flags hidden dotfiles/dot-directories, broken/escaping symlinks, unexpected binary blobs, and invisible/BiDi Unicode characters.
2. **Static Vulnerability Rules With Actionable Fixes**:
   - Detects remote-pipe shell execution, obfuscated base64 decode-to-shell chains, sensitive credential/key directory reads, environment dumps, and dynamic code execution—printing a concrete `-> Fix:` remediation on every finding (and `"fix"` in `--json`).
   - Supports `--fix-safe` to automatically clean `.DS_Store`, `__pycache__`, and invisible/BiDi Unicode characters.
3. **NVIDIA SkillSpector & Signed Package Verification**:
   - Automatically invokes `skillspector scan <target> --no-llm --format json` when `skillspector` is available on `PATH`.
   - Fails on any `CRITICAL` or `HIGH` SkillSpector findings.
   - For NVIDIA-Verified or OCI-packaged skills, verify package signatures/digests before extracting or installing.
4. **Optional Local Ollama Semantic Review (`--with-ollama`)**:
   - Sends `SKILL.md` and a concise summary of `scripts/` to local Ollama (`qwen2.5-coder:7b` by default) to detect mismatches between declared `description` intent and actual instructions/code.

## Manual Review Checklist

Automated static `PASS` verdicts do not guarantee safety against semantic, shell-argument injection, or runtime-only attacks. Always review [references/threat-checklist.md](references/threat-checklist.md) for high-privilege or third-party skills before installation.
