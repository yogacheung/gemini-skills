---
name: doc-coauthoring-flow
description: Guides structured 3-stage collaborative document drafting (context gathering, section-by-section diff-style edits, and fresh-reader verification) with a precision-preserving plain-language mode that retains all numbers, conditions, and caveats. Don't use for post-hoc AI-tell cleanup or house-style rewrites (use prose-humanizer-scrubber).
---

# Collaborative Document Co-Authoring Flow

Use this skill when co-authoring design docs, PRDs, proposals, decision memos, or architecture specs where one-shot generation produces generic filler or misses stakeholder constraints.

## Stage 1: Context Gathering & Outline Lock

1. **Collect inputs before drafting (use `grill-me` frontier-round protocol):**
   - Look up discoverable facts from referenced repo files/notes first.
   - Ask unresolved decisions together in numbered `❓` / `➡️` frontier rounds covering target audience, decision/outcome needed, hard constraints/non-goals, and key metrics/dates.
2. **Propose a section outline**:
   - Share a compact section-by-section outline (headings + 1-line goal per section) and confirm scope before writing prose.

## Stage 2: Section-by-Section Diff-Style Drafting

- Draft **one section at a time** (or a small group of tightly linked sections) so the user can steer early.
- When revising an existing document, present **targeted diff-style edits** (what changes and why) rather than silently rewriting untouched paragraphs.
- Keep open questions explicitly marked inline as `[OPEN: <question>]` instead of papering over uncertainty with vague language.

### Precision-Preserving Plain-Language Mode

When simplifying dense legal, policy, financial, or engineering prose:
- Shorten sentence structure and replace jargon with plain words.
- **Never drop** exact numbers, thresholds, dates, eligibility conditions, exceptions, or caveats.
- Verify every `"unless"`, `"except"`, `"at least"`, and numeric bound from the original survives in the plain-language revision.

## Stage 3: Fresh-Reader Test

Before finalizing, read the complete document as an informed newcomer with zero prior chat context using [resources/COAUTHOR_CHECKLIST.md](resources/COAUTHOR_CHECKLIST.md):
- Flag undefined acronyms, unexplained jumps in logic, missing owners/dates, or contradictory numbers across sections.
- Confirm every `[OPEN: ...]` marker is either resolved or placed in an explicit **Open Decisions** table.
