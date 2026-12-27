---
name: prose-humanizer-scrubber
description: Strips AI-writing tells, invisible Unicode/NBSP artifacts, em-dash overuse, and corporate bot phrasing across three modes—general prose (2-pass Wikipedia Signs-of-AI-writing rewrite), technical docs/READMEs/RFCs/papers (strict metric/citation/code preservation), and house-style team voice (commits, PR reviews, release notes)—backed by scrub_ai_footprints.py. Don't use for creative fiction, language translation, or CI/PR log triage (use gh-ci-pr-loop).
---

# Prose Humanizer, Technical De-AI & Team Voice

Unified writing-quality skill combining deterministic footprint scrubbing with three mode-specific editing rulesets. Select the mode that matches the artifact before editing.

## Step 1: Deterministic Footprint Scrub (Script First)

Run the bundled stdlib Python scrubber on Markdown/text drafts to flag invisible zero-width chars (`U+200B`–`U+200D`, `U+FEFF`), stray NBSP (`U+00A0`), em-dash overuse, and high-frequency AI clichés:

```bash
python3 .agents/skills/prose-humanizer-scrubber/scripts/scrub_ai_footprints.py /path/to/draft.md
python3 .agents/skills/prose-humanizer-scrubber/scripts/scrub_ai_footprints.py /path/to/draft.md --json
python3 .agents/skills/prose-humanizer-scrubber/scripts/scrub_ai_footprints.py /path/to/draft.md --fix
```

Run `--help` for all flags (`--fix`, `--output`, `--json`, `--max-em-dashes`).

## Step 2: Apply the Matching Mode

### Mode A — General Prose, Newsletters, Blog Posts & Memos
Consult [references/wikipedia-ai-signs.md](references/wikipedia-ai-signs.md) across two passes:
1. **Pass 1 (Structural & Lexical Rewrite):** Cut "Not X, but Y" antithesis loops, staged run-ups, pseudo-deep aphorisms, rule-of-three padding, and generic summary closers. Vary sentence cadence; if the user provides a 1–2 paragraph **voice sample**, match its tone and contractions.
2. **Pass 2 (Cold Audit):** Re-read asking *"What phrases or rhythms still sound obviously AI-generated?"* and tighten any surviving synthetic transitions.

### Mode B — Technical Docs, READMEs, RFCs & Research Papers
Consult [references/ai-pattern-catalog.md](references/ai-pattern-catalog.md):
- Strip inflated transitions (`Moreover`, `Furthermore`, `Delve into`), hollow intensifiers (`robust`, `seamless`, `cutting-edge`, `leverage`), and formulaic triplets.
- Prefer active voice, short declarative sentences, and concrete verifiable behavior.
- **Diff-check fidelity:** Every URL, DOI, BibTeX key, number, benchmark, flag name, and code span must match the input verbatim.

### Mode C — House Style & Team Voice (Commits, PR Reviews, Release Notes)
Load `STYLE_GUIDE.md` / `VOICE.md` / `docs/style-guide.md` if present; otherwise apply defaults and offer [resources/STYLE_GUIDE_TEMPLATE.md](resources/STYLE_GUIDE_TEMPLATE.md):
- **Git commits:** Imperative Conventional Commit subject (`<= 72` chars); optional short body explaining *why*.
- **PR review comments:** Lead with `nit:`, `question:`, or `blocking:`, cite the line/invariant, and propose a minimal fix.
- **Release / team announcements:** Lead with what changed, who is affected, required action, and rollback contact.
- Cut robotic praise (`Great catch!`), filler greetings, and banned corporate words (`synergy`, `circle back`, `utilize`, `hope this helps`).

## Hard Invariants (All Modes)

- Never alter fenced code blocks, inline code spans, CLI commands, LaTeX math (`$...$`, `$$...$$`), URLs, DOIs, BibTeX keys, numbers, or verbatim quotes.
- Never invent benchmarks, caveats, personal anecdotes, or claims absent from the source draft.
