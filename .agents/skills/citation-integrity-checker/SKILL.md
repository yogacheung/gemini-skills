---
name: citation-integrity-checker
description: Verifies LaTeX, BibTeX, and Markdown citations for undefined keys, unused entries, placeholder URLs/DOIs, and malformed arXiv IDs before paper or report submission. Don't use for prose style or AI-cliché cleanup (use de-ai-technical-writer or prose-humanizer-scrubber).
---

# Citation Integrity Checker

Audits academic papers, technical reports, and Markdown manuscripts so every `\cite{...}` key, BibTeX entry, DOI, and arXiv reference is structurally valid and traceable before submission.

## Workflow

1. **Run the Deterministic Citation Checker**:
   - Scan a paper directory or single `.tex` / `.bib` / `.md` file:
     ```bash
     python3 .agents/skills/citation-integrity-checker/scripts/check_citations.py <path>
     python3 .agents/skills/citation-integrity-checker/scripts/check_citations.py <path> --json --strict
     ```
   - Run `--help` to inspect all options.
2. **Fix Structural & Key Mismatches**:
   - Resolve any **undefined `\cite{...}` keys** missing from `.bib` files.
   - Remove or cite **unused `.bib` entries** to keep camera-ready bibliographies clean.
   - Replace placeholder tokens (`TBD`, `TODO`, `example.com`, `0000.00000`) and fix malformed DOIs (`10.<registrant>/<suffix>`) or arXiv IDs (`YYMM.NNNNN`).
3. **Verify Primary Sources**:
   - For every cited external URL, DOI, or arXiv ID, confirm the paper title, authors, and publication year match the primary source before finalizing.
   - Never invent missing bibliographic metadata; flag unverified entries for manual author confirmation.
