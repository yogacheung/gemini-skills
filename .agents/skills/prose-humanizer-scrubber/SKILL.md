---
name: prose-humanizer-scrubber
description: Humanizes general prose, blog posts, newsletters, and memos via a 2-pass Wikipedia Signs-of-AI-writing rewrite, final AI-tell audit, optional user voice calibration, and deterministic invisible-Unicode/em-dash/cliché scrubbing while preserving code blocks, LaTeX math, and URLs. Don't use for technical RFCs/READMEs/academic papers (use de-ai-technical-writer) or commit/PR text (use house-style-voice).
---

# Prose Humanizer & AI-Footprint Scrubber

Use this skill to remove mechanical LLM prose habits and invisible formatting artifacts from essays, blog posts, product updates, newsletters, and internal memos while keeping the author's real meaning, links, math, and code blocks untouched.

## Step 1: Deterministic Footprint Scrub (Script First)

Before editing prose by hand, run the bundled stdlib Python scrubber to detect invisible zero-width characters (`U+200B`–`U+200D`, `U+FEFF`), stray non-breaking spaces (`U+00A0`), em-dash overuse, and high-frequency AI clichés:

```bash
# Audit only (report JSON or human-readable findings)
python3 .agents/skills/prose-humanizer-scrubber/scripts/scrub_ai_footprints.py /path/to/draft.md
python3 .agents/skills/prose-humanizer-scrubber/scripts/scrub_ai_footprints.py /path/to/draft.md --json

# Strip invisible zero-width characters & NBSP in-place (preserving code blocks, $...$, and URLs)
python3 .agents/skills/prose-humanizer-scrubber/scripts/scrub_ai_footprints.py /path/to/draft.md --fix
```

Run `--help` to inspect all flags (`--fix`, `--output`, `--json`, `--max-em-dashes`).

## Step 2: Two-Pass Humanizer Workflow

Consult [references/wikipedia-ai-signs.md](references/wikipedia-ai-signs.md) during both passes:

1. **Pass 1 — Structural & Lexical Rewrite**:
   - Eliminate Wikipedia *Signs of AI writing* patterns: "Not X, but Y" antithesis loops, staged run-ups ("Here's the kicker:"), pseudo-deep aphorisms, rule-of-three padding, puffed-up importance, and banned cliché buzzwords.
   - Vary sentence length and rhythm; replace generic summary closers with a concrete final point (or stop when the argument is done).
   - If the user provides a **voice sample** (1–2 paragraphs of their own writing), match its sentence cadence, contractions, and formality level.
2. **Pass 2 — Final "Obviously AI-Generated?" Audit**:
   - Re-read the Pass 1 draft cold and ask: *"What phrases or sentence rhythms here still read as obviously AI-generated?"*
   - Tighten any surviving synthetic transitions, symmetrical parallel clauses, or throat-clearing openers.

## Hard Preservation Rules

- Never alter fenced code blocks, inline code spans, LaTeX math (`$...$`, `$$...$$`), URLs, or factual numbers/quotes.
- Never invent personal anecdotes or claims not present in the source draft.
