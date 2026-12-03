#!/usr/bin/env python3
"""Deterministic local document generator for PDF, XLSX, SVG, DOCX, and PPTX."""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from html import escape as xml_escape
from pathlib import Path
from typing import Any


def default_spec(title: str) -> dict[str, Any]:
    return {
        "title": title,
        "subtitle": "Generated locally by local-doc-forge",
        "sections": [
            {
                "heading": "Summary",
                "body": "Deterministic local report generated without external cloud dependencies.",
            }
        ],
        "table": [
            ["Metric", "Value", "Status"],
            ["Build Mode", "Local Python", "PASS"],
            ["Validation", "Header & Size Check", "PASS"],
        ],
    }


def load_spec(title: str, input_json: str | None) -> dict[str, Any]:
    spec = default_spec(title)
    if input_json:
        raw = json.loads(Path(input_json).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("--input-json must contain a JSON object.")
        spec.update(raw)
        if title and "title" not in raw:
            spec["title"] = title
    return spec


def _pdf_escape(text: str) -> str:
    ascii_text = text.encode("latin-1", errors="replace").decode("latin-1")
    return ascii_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_pdf_stdlib(spec: dict[str, Any], out: Path) -> str:
    """Write a minimal, standards-compliant PDF 1.4 file using Python stdlib only."""
    lines: list[tuple[int, str]] = [(18, str(spec.get("title", "Report")))]
    if spec.get("subtitle"):
        lines.append((11, str(spec["subtitle"])))
    lines.append((10, ""))

    for sec in spec.get("sections", []):
        lines.append((13, str(sec.get("heading", ""))))
        body = str(sec.get("body", ""))
        for chunk_start in range(0, max(len(body), 1), 85):
            lines.append((10, body[chunk_start : chunk_start + 85]))
        lines.append((10, ""))

    table = spec.get("table", [])
    if table:
        lines.append((12, "Data Table"))
        for row in table:
            lines.append((10, " | ".join(str(cell) for cell in row)))

    stream_cmds = ["BT"]
    y = 750
    for size, text in lines:
        if y < 60:
            break
        if text:
            stream_cmds.append(f"/F1 {size} Tf")
            stream_cmds.append(f"1 0 0 1 54 {y} Tm")
            stream_cmds.append(f"({_pdf_escape(text)}) Tj")
        y -= size + 7
    stream_cmds.append("ET")
    stream_bytes = ("\n".join(stream_cmds) + "\n").encode("latin-1")

    title_meta = _pdf_escape(str(spec.get("title", "Report")))
    objects: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"endstream\nendobj\n"
        ),
        f"6 0 obj\n<< /Title ({title_meta}) /Producer (local-doc-forge) >>\nendobj\n".encode("latin-1"),
    ]

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    buf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info 6 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin-1")
    )
    out.write_bytes(bytes(buf))
    return "stdlib-pdf-1.4"


def write_pdf(spec: dict[str, Any], out: Path) -> str:
    try:
        from reportlab.lib.pagesizes import letter  # type: ignore
        from reportlab.pdfgen import canvas  # type: ignore
    except ImportError:
        return write_pdf_stdlib(spec, out)

    c = canvas.Canvas(str(out), pagesize=letter)
    c.setTitle(str(spec.get("title", "Report")))
    y = 750
    c.setFont("Helvetica-Bold", 16)
    c.drawString(54, y, str(spec.get("title", "Report")))
    y -= 24
    if spec.get("subtitle"):
        c.setFont("Helvetica", 11)
        c.drawString(54, y, str(spec["subtitle"]))
        y -= 24
    for sec in spec.get("sections", []):
        c.setFont("Helvetica-Bold", 12)
        c.drawString(54, y, str(sec.get("heading", "")))
        y -= 16
        c.setFont("Helvetica", 10)
        c.drawString(54, y, str(sec.get("body", ""))[:100])
        y -= 22
    c.save()
    return "reportlab"


def write_svg(spec: dict[str, Any], out: Path) -> str:
    title = xml_escape(str(spec.get("title", "Report")))
    subtitle = xml_escape(str(spec.get("subtitle", "")))
    rows = spec.get("table", [])
    height = max(240, 140 + len(rows) * 32)

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{height}" viewBox="0 0 800 {height}">',
        '  <rect width="800" height="100%" fill="#0f172a" rx="12"/>',
        '  <rect x="24" y="24" width="752" height="72" fill="#1e293b" rx="8"/>',
        f'  <text x="44" y="56" fill="#f8fafc" font-family="sans-serif" font-size="22" font-weight="bold">{title}</text>',
        f'  <text x="44" y="80" fill="#94a3b8" font-family="sans-serif" font-size="13">{subtitle}</text>',
    ]
    y = 128
    for idx, row in enumerate(rows):
        bg = "#1e293b" if idx == 0 else "#0f172a"
        fg = "#38bdf8" if idx == 0 else "#e2e8f0"
        svg_parts.append(f'  <rect x="24" y="{y - 18}" width="752" height="28" fill="{bg}" rx="4"/>')
        row_text = xml_escape("  |  ".join(str(cell) for cell in row))
        svg_parts.append(
            f'  <text x="40" y="{y}" fill="{fg}" font-family="monospace" font-size="13">{row_text}</text>'
        )
        y += 32
    svg_parts.append("</svg>\n")
    out.write_text("\n".join(svg_parts), encoding="utf-8")
    return "stdlib-svg"


def _col_letter(idx: int) -> str:
    res = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def write_xlsx_stdlib(spec: dict[str, Any], out: Path) -> str:
    """Write a minimal valid OOXML .xlsx workbook using Python stdlib zipfile."""
    rows: list[list[Any]] = [[spec.get("title", "Report")]]
    if spec.get("subtitle"):
        rows.append([spec["subtitle"]])
    rows.append([])
    for row in spec.get("table", []):
        rows.append(list(row))

    sheet_rows: list[str] = []
    for r_idx, row in enumerate(rows, start=1):
        cells: list[str] = []
        for c_idx, val in enumerate(row):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cells.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                text = xml_escape(str(val))
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>')
        sheet_rows.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows)}</sheetData>'
        "</worksheet>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Report" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return "stdlib-ooxml"


def write_xlsx(spec: dict[str, Any], out: Path) -> str:
    try:
        import openpyxl  # type: ignore
    except ImportError:
        return write_xlsx_stdlib(spec, out)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append([spec.get("title", "Report")])
    if spec.get("subtitle"):
        ws.append([spec["subtitle"]])
    ws.append([])
    for row in spec.get("table", []):
        ws.append(list(row))
    wb.save(str(out))
    return "openpyxl"


def write_docx(spec: dict[str, Any], out: Path) -> str:
    try:
        import docx  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'python-docx'. Install with: pip install python-docx"
        ) from exc

    doc = docx.Document()
    doc.add_heading(str(spec.get("title", "Report")), level=1)
    if spec.get("subtitle"):
        doc.add_paragraph(str(spec["subtitle"]))
    for sec in spec.get("sections", []):
        doc.add_heading(str(sec.get("heading", "")), level=2)
        doc.add_paragraph(str(sec.get("body", "")))
    doc.save(str(out))
    return "python-docx"


def write_pptx(spec: dict[str, Any], out: Path) -> str:
    try:
        from pptx import Presentation  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Missing optional dependency 'python-pptx'. Install with: pip install python-pptx"
        ) from exc

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = str(spec.get("title", "Report"))
    if len(slide.placeholders) > 1:
        slide.placeholders[1].text = str(spec.get("subtitle", ""))
    prs.save(str(out))
    return "python-pptx"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate deterministic local PDF, XLSX, SVG, DOCX, or PPTX reports."
    )
    parser.add_argument(
        "--format",
        required=True,
        choices=("pdf", "svg", "xlsx", "docx", "pptx"),
        help="Output document format.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Destination file path.",
    )
    parser.add_argument(
        "--title",
        default="Technical Report",
        help="Report title (default: 'Technical Report').",
    )
    parser.add_argument(
        "--input-json",
        default=None,
        help="Optional JSON file specifying title, subtitle, sections, and table rows.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON status.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        spec = load_spec(args.title, args.input_json)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        if args.json:
            print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    writers = {
        "pdf": write_pdf,
        "svg": write_svg,
        "xlsx": write_xlsx,
        "docx": write_docx,
        "pptx": write_pptx,
    }
    try:
        engine = writers[args.format](spec, out)
    except RuntimeError as exc:
        if args.json:
            print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    size = out.stat().st_size if out.is_file() else 0
    result = {
        "status": "PASS" if size > 0 else "FAIL",
        "format": args.format,
        "engine": engine,
        "output": str(out),
        "bytes": size,
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Built {args.format.upper()} ({engine}): {out} ({size} bytes)")
    return 0 if size > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
