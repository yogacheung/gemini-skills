---
name: study-visual-forge
description: Transforms any topic, codebase, document, or lesson into interactive, offline-ready Mind Maps (SVG with collapsible branches), Flash Cards (3D flip, hints, mastery tracking, Anki CSV export), and print-ready Cheat Sheets (searchable multi-column quick reference with PDF print layout) from one unified JSON study pack with bilingual EN/ZH support and deterministic schema/accessibility auditing. Don't use for 3D isometric machines or exploded views (use iso-mechanica), static DOCX/XLSX/PPTX office files (use local-doc-forge), or video animations (use manim-explainer).
---

# Study Visual Forge

Build interactive, zero-CDN **Mind Maps**, **Flash Cards**, and **Cheat Sheets** from a single structured `study_pack.json`—turning complex technical topics, STEM lessons, API docs, or study notes into durable, inspectable learning tools.

## When to Use
- Visualizing a concept hierarchy as an interactive, exportable **Mind Map** (`--mode mindmap`).
- Creating active-recall **Flash Cards** with 3D flip, hints, mastery tracking, and Anki `.csv` export (`--mode flashcards`).
- Producing a dense, searchable, print-to-PDF **Cheat Sheet** quick reference (`--mode cheatsheet`).
- Generating a unified **All-in-One Study Studio** combining all three views from one source of truth (`--mode all`).

## When Not to Use
- 3D isometric mechanical simulators or exploded assembly views -> use `iso-mechanica`.
- Raw Office/PDF documents (DOCX, XLSX, PPTX) -> use `local-doc-forge`.
- Rendered math/code explainer videos -> use `manim-explainer` or `remotion-video-studio`.

## Workflow

### Step 1: Scaffold a Typed Study Pack
Initialize a starter JSON pack for the target domain (`software`, `stem`, or `business`):
```bash
python3 scripts/study_forge.py init study_pack.json --topic "HTTP & REST APIs" --preset software
```

### Step 2: Populate Mind Map, Flash Cards & Cheat Sheet Data
Edit `study_pack.json` following [references/study-pack-schema.md](references/study-pack-schema.md):
- **`mindmap`**: Hierarchical tree (`root` -> colored `branches` -> `children`) with short scannable labels, icons, and optional `note` tooltips.
- **`flashcards`**: High-signal active-recall cards (`id`, `tag`, `front`, `back`, `hint`, `difficulty`)—one concept per card, never walls of prose.
- **`cheatsheet`**: Categorized quick-reference cards (`category`, `title`, `items` with `term`, `detail`, and optional `code` snippet) plus key gotchas.
- All text fields support plain strings or bilingual `{"en": "...", "zh": "..."}` objects.

### Step 3: Run the Deterministic Audit Gate
Validate tree structure (no cycles/empty branches), flashcard completeness (no duplicate IDs or empty answers), and cheat sheet density before rendering:
```bash
python3 scripts/study_forge.py audit study_pack.json --json
```
Fix any reported errors until `"status": "pass"`.

### Step 4: Render Interactive Studio & Export Anki Deck (Evidence Gate)
Compile the audited pack into a self-contained, zero-CDN interactive studio (and optional Anki CSV):
```bash
python3 scripts/study_forge.py render study_pack.json --mode all --output study_studio.html
python3 scripts/study_forge.py export-anki study_pack.json --output flashcards_anki.csv
python3 scripts/study_forge.py audit study_pack.json --html study_studio.html --json
```
- Supported `--mode` values: `all`, `mindmap`, `flashcards`, `cheatsheet`.
- Confirm exit code `0` (`"status": "pass"`, zero external CDN links, ARIA/keyboard/`prefers-reduced-motion` verified) and report exact counts (nodes, cards, cheat-sheet items).

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "I'll just output a plain Markdown list instead of running `study_forge.py`." | Plain lists lack interactive SVG branching, 3D card flip, mastery tracking, Anki export, and print-ready cheat-sheet layout; always compile through the CLI. |
| "I'll stuff 5 facts onto one flashcard to save time." | Multi-fact cards break active recall; keep each card atomic (one clear question -> one crisp answer). |
| "Skip `audit --html`, the JSON looks fine." | Unaudited packs hide broken branch nesting, duplicate card IDs, or external CDN leaks; always run `audit --html --json` and cite exit code `0`. |
