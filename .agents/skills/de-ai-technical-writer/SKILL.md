---
name: de-ai-technical-writer
description: Strips AI-writing tells (inflated transitions, formulaic triplets, hedge padding, and generic summary closers) from technical docs, READMEs, RFCs, and research papers while preserving technical facts, metrics, citations, URLs, and code blocks intact. Don't use for creative fiction, marketing copywriting, or translating languages.
---

# De-AI Technical Writer

Use this skill to edit technical prose—READMEs, architecture docs, design RFCs, changelogs, and academic papers—so it reads like a direct, precise engineer wrote it rather than a language model.

## Hard Invariants (Never Violate)

1. **Preserve all technical facts**: Keep every number, benchmark, flag name, error code, version, and complexity bound exact.
2. **Preserve all links and citations**: Never alter, drop, or rewrite URLs, DOIs, BibTeX keys, or footnote references.
3. **Leave code blocks untouched**: Do not modify fenced code blocks, inline code identifiers, CLI commands, or math formulas (`$...$`, `$$...$$`) unless explicitly asked.
4. **No new claims**: Never invent benchmarks, motivations, or caveats that were not in the source draft.

## Editing Workflow

1. **Read the full draft** and identify the audience (developer README, RFC, or academic paper).
2. **Strip AI tells** using [references/ai-pattern-catalog.md](references/ai-pattern-catalog.md):
   - Cut inflated transitions (`Moreover`, `Furthermore`, `Delve into`, `In today's rapidly evolving landscape`).
   - Break formulaic triplets (`fast, reliable, and scalable`) into concrete, verifiable specifics.
   - Replace hollow intensifiers (`robust`, `seamless`, `cutting-edge`, `game-changing`, `leverage`) with plain verbs and measurable behavior.
   - Delete generic throat-clearing intros and repetitive "In conclusion..." summary paragraphs.
   - Prefer active voice, short declarative sentences, and varied sentence lengths.
3. **Diff-check technical fidelity**: Confirm every URL, citation, number, and code span from the input still appears accurately in the output.
4. **Output cleanly**: Return the revised prose directly, followed by a brief 2–3 bullet list of removed patterns only if the user asked for a critique.
