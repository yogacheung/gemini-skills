# Gemini / Antigravity Skills Roadmap & Task Suite

This repository tracks the research, gap analysis, and build tasks for creating high-impact, security-vetted [Agent Skills](https://agentskills.io/home) tailored specifically for **Google Antigravity** (App, CLI, and IDE) and **Gemini** workflows.

## Background

Following the release of the open [Agent Skills specification](https://agentskills.io/specification) (`SKILL.md`) and Google's June 2026 transition from personal Gemini CLI to [Antigravity CLI](https://www.davidmbitton.com/blog/gemini-cli-vs-claude-code/), Antigravity supports standard `SKILL.md` bundles out of the box. However, while Claude Code and OpenAI Codex have mature, battle-tested skill ecosystems, most existing Gemini/Antigravity repositories are raw ports of Claude prompts that ignore Antigravity's runtime limits, Gemini's execution failure modes, and Google-native tooling.

## Documents in This Repository

- **[`SKILL_GAP_ANALYSIS.md`](./SKILL_GAP_ANALYSIS.md)** — Comparative study of popular Claude Code and OpenAI Codex skills, what already exists for Antigravity, Antigravity's technical constraints (20K-token customization budget, 24 KB / 800-line ceilings), and 10 prioritized skills to build.
- **[`ANTIGRAVITY_TASKS.md`](./ANTIGRAVITY_TASKS.md)** — Structured, multi-phase build tasks for Antigravity to implement each skill under `.agents/skills/`, run functional tests, and pass a mandatory security & malware verification gate before pushing to Git.

## Target Skill Layout (Monorepo)

All skills live in this single monorepo under `.agents/skills/<skill-name>/` and follow the [Antigravity Agent Skills specification](https://antigravity.google/docs/skills/):

```text
gemini-skills/
├── README.md
├── SKILL_GAP_ANALYSIS.md
├── ANTIGRAVITY_TASKS.md
├── .gitignore
└── .agents/
    └── skills/
        └── <skill-name>/
            ├── SKILL.md      # Required: YAML frontmatter (name, description + negative triggers) & <500 lines
            ├── scripts/      # Optional: deterministic Python/Bash helpers (--help supported)
            ├── references/   # Optional: deep docs loaded on demand (1 level deep)
            ├── resources/    # Optional: templates, schemas, or static checklists
            └── examples/     # Optional: worked examples
```

### Selective Installation (Keeping Under the 20K Token Budget)

Because Antigravity shares a 20,000-token customization budget across all active skills, install only the skills you need rather than loading everything globally:

```bash
# Install a single skill into your current workspace
mkdir -p .agents/skills && cp -R /path/to/gemini-skills/.agents/skills/<skill-name> .agents/skills/

# Or symlink a single skill globally (point directly to the folder containing SKILL.md)
ln -s /path/to/gemini-skills/.agents/skills/<skill-name> ~/.gemini/config/skills/<skill-name>
```

## Security & Pre-Push Policy

Every skill must pass the verification gate defined in [`ANTIGRAVITY_TASKS.md`](./ANTIGRAVITY_TASKS.md) before `git push`:
1. **Static & YARA Scanning**: Run [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) (`skillspector scan <path> --no-llm --format json`) with zero critical/high findings.
2. **Manual & Semantic Audit**: Verify no hidden dotfiles, symlinks escaping the skill root, `curl | bash` patterns, `~/.ssh` or env-var exfiltration, or unpinned third-party downloads (mitigating static-scanner blind spots highlighted by [Checkmarx's SkillSpector research](https://checkmarx.com/zero-post/nvidia-skillspector-safe-verdicts-dont-mean-the-skill-is-safe/)).
3. **Functional & Budget Tests**: Confirm `SKILL.md` stays within Antigravity's [size limits](https://antigravity.google/docs/skills/) and passes end-to-end test prompts.
