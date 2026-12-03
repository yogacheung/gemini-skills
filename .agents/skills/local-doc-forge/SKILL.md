---
name: local-doc-forge
description: Generates and inspects local PDF, DOCX, XLSX, PPTX, and SVG documents via deterministic Python scripts with graceful dependency checks and zero cloud sandbox assumptions. Don't use for cloud Google Docs/Sheets/Slides editing, OCR on scanned images, or raster image generation.
---

# Local Document Forge

Use this skill to generate structured local documents (PDF, XLSX, SVG, DOCX, PPTX) and inspect generated PDFs using deterministic Python scripts instead of ad-hoc inline code.

## Format Routing

| Format | Script & Flag | Default Engine / Optional Dependency |
| :--- | :--- | :--- |
| **PDF** | `build_report.py --format pdf` | Built-in stdlib PDF 1.4 writer (uses `reportlab` if installed) |
| **XLSX** | `build_report.py --format xlsx` | Built-in stdlib OOXML writer (uses `openpyxl` if installed) |
| **SVG** | `build_report.py --format svg` | Built-in stdlib XML/SVG generator |
| **DOCX** | `build_report.py --format docx` | Requires `python-docx` (graceful exit `2` with install hint if missing) |
| **PPTX** | `build_report.py --format pptx` | Requires `python-pptx` (graceful exit `2` with install hint if missing) |
| **PDF Audit** | `inspect_pdf.py <file.pdf>` | Uses `pypdf` if installed, with stdlib header/page/text fallback |

## Usage

Generate a report from defaults or a JSON spec (`--input-json`):

```bash
python3 .agents/skills/local-doc-forge/scripts/build_report.py \
  --format pdf \
  --title "Q4 Architecture Review" \
  --output /tmp/report.pdf

python3 .agents/skills/local-doc-forge/scripts/build_report.py \
  --format xlsx \
  --title "Benchmark Results" \
  --output /tmp/benchmarks.xlsx

python3 .agents/skills/local-doc-forge/scripts/build_report.py \
  --format svg \
  --title "Pipeline Overview" \
  --output /tmp/overview.svg
```

Inspect a generated PDF to confirm valid structure, page count, and readable text:

```bash
python3 .agents/skills/local-doc-forge/scripts/inspect_pdf.py /tmp/report.pdf --json
```

Run `--help` on either script to inspect all flags and JSON input schema.

## Verification Workflow

1. Write structured content to a temporary JSON spec (or pass `--title` directly).
2. Generate the target file into the requested output path (use `/tmp/` for smoke tests).
3. Confirm non-zero byte size and valid format header (`%PDF-`, `PK` for OOXML, `<svg` for SVG).
4. For PDFs, run `inspect_pdf.py` to confirm page count `>= 1` and expected text content.
