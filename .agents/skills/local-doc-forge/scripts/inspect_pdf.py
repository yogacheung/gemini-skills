#!/usr/bin/env python3
"""Inspect a local PDF file for valid header, page count, metadata, and extracted text."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PAGE_OBJ_RE = re.compile(rb"/Type\s*/Page\b(?!s)")
TITLE_RE = re.compile(rb"/Title\s*\(([^)]{0,200})\)")
TEXT_LITERAL_RE = re.compile(rb"\(([^()]{1,200})\)\s*Tj")


def inspect_pdf_stdlib(pdf_path: Path, raw: bytes, max_chars: int) -> dict[str, Any]:
    header_line = raw[:16].decode("latin-1", errors="replace").splitlines()[0]
    pages = len(PAGE_OBJ_RE.findall(raw))
    title_match = TITLE_RE.search(raw)
    title = title_match.group(1).decode("latin-1", errors="replace") if title_match else None
    snippets = [
        m.group(1).decode("latin-1", errors="replace")
        for m in TEXT_LITERAL_RE.finditer(raw)
    ]
    preview = " ".join(snippets)[:max_chars]
    return {
        "engine": "stdlib-fallback",
        "header": header_line,
        "pages": pages,
        "title": title,
        "text_preview": preview,
        "note": "Install 'pypdf' for full text extraction from compressed streams.",
    }


def inspect_pdf_file(pdf_path: Path, max_chars: int) -> dict[str, Any]:
    raw = pdf_path.read_bytes()
    if not raw.startswith(b"%PDF-"):
        return {
            "status": "FAIL",
            "path": str(pdf_path),
            "bytes": len(raw),
            "error": "File does not start with valid '%PDF-' magic header.",
        }

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        meta = reader.metadata or {}
        text_parts = [(page.extract_text() or "") for page in reader.pages]
        info: dict[str, Any] = {
            "engine": "pypdf",
            "header": raw[:16].decode("latin-1", errors="replace").splitlines()[0],
            "pages": len(reader.pages),
            "title": getattr(meta, "title", None),
            "text_preview": "\n".join(text_parts).strip()[:max_chars],
        }
    except ImportError:
        info = inspect_pdf_stdlib(pdf_path, raw, max_chars)

    status = "PASS" if info["pages"] >= 1 else "FAIL"
    return {
        "status": status,
        "path": str(pdf_path),
        "bytes": len(raw),
        **info,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect a local PDF file for valid header, page count, metadata, and text preview."
    )
    parser.add_argument("pdf_path", help="Path to the PDF file to inspect.")
    parser.add_argument(
        "--max-chars",
        type=int,
        default=500,
        help="Maximum characters of extracted text preview (default: 500).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    pdf_path = Path(args.pdf_path)
    if not pdf_path.is_file():
        msg = f"PDF file not found: {pdf_path}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    result = inspect_pdf_file(pdf_path, max_chars=args.max_chars)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"PDF Inspect: {result['status']} ({result.get('engine', 'n/a')})")
        if result.get("error"):
            print(f"  Error:  {result['error']}")
        else:
            print(f"  Path:   {result['path']} ({result['bytes']} bytes)")
            print(f"  Header: {result['header']}")
            print(f"  Pages:  {result['pages']}")
            if result.get("title"):
                print(f"  Title:  {result['title']}")
            if result.get("text_preview"):
                print(f"  Text:   {result['text_preview'][:200]}")

    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
