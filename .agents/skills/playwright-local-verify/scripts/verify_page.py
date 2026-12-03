#!/usr/bin/env python3
"""Headless Playwright verifier for local web pages (viewports, console errors, screenshots)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

VIEWPORT_PRESETS: dict[str, tuple[int, int]] = {
    "desktop": (1440, 900),
    "mobile": (375, 812),
}
VIEWPORT_RE = re.compile(r"^(\d{3,4})x(\d{3,4})$")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def parse_viewport(raw: str) -> tuple[int, int]:
    """Parse a viewport preset ('desktop', 'mobile') or 'WxH' string."""
    key = raw.strip().lower()
    if key in VIEWPORT_PRESETS:
        return VIEWPORT_PRESETS[key]
    match = VIEWPORT_RE.match(key)
    if not match:
        raise argparse.ArgumentTypeError(
            f"Invalid viewport '{raw}'. Use 'desktop', 'mobile', or '<width>x<height>' (e.g., 1440x900)."
        )
    width, height = int(match.group(1)), int(match.group(2))
    if not (200 <= width <= 4096 and 200 <= height <= 4096):
        raise argparse.ArgumentTypeError(
            f"Viewport dimensions out of range ({width}x{height}); expected 200..4096."
        )
    return width, height


def validate_url(url: str, allow_remote: bool) -> str:
    """Validate URL scheme and enforce localhost-only default unless allow_remote is set."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme '{parsed.scheme}'; expected http or https.")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("URL is missing a hostname.")
    if not allow_remote and host not in LOCAL_HOSTS:
        raise ValueError(
            f"Refusing non-local host '{host}' without --allow-remote (allowed: localhost, 127.0.0.1, ::1)."
        )
    return url


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify a local web page with headless Playwright Chromium across desktop/mobile "
            "viewports, capturing HTTP status, console/page errors, and optional PNG screenshots."
        )
    )
    parser.add_argument(
        "--url",
        required=True,
        help="Target URL to verify (localhost/127.0.0.1 by default).",
    )
    parser.add_argument(
        "--viewport",
        default="1440x900",
        help="Viewport preset ('desktop'=1440x900, 'mobile'=375x812) or 'WxH' (default: 1440x900).",
    )
    parser.add_argument(
        "--screenshot",
        default=None,
        help="Optional output PNG path for a full-page screenshot.",
    )
    parser.add_argument(
        "--wait-until",
        choices=("load", "domcontentloaded", "networkidle"),
        default="networkidle",
        help="Playwright navigation wait condition (default: networkidle).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=15000,
        help="Navigation timeout in milliseconds (default: 15000).",
    )
    parser.add_argument(
        "--allow-remote",
        action="store_true",
        help="Allow verifying non-localhost URLs.",
    )
    parser.add_argument(
        "--executable-path",
        default=None,
        help="Optional path to an existing Chromium/Chrome executable.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    return parser


def emit(report: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(report, indent=2))
        return
    status = report.get("status", "FAIL")
    print(f"Playwright Verify: {status}")
    if report.get("error"):
        print(f"  Error: {report['error']}")
        return
    print(f"  URL:            {report['url']}")
    print(f"  Viewport:       {report['viewport']}")
    print(f"  HTTP Status:    {report['http_status']}")
    print(f"  Title:          {report['title']}")
    print(f"  Console Errors: {len(report['console_errors'])}")
    print(f"  Page Errors:    {len(report['page_errors'])}")
    if report.get("screenshot"):
        print(f"  Screenshot:     {report['screenshot']} ({report['screenshot_bytes']} bytes)")
    for err in report["console_errors"]:
        print(f"  [CONSOLE ERROR] {err}")
    for err in report["page_errors"]:
        print(f"  [PAGE ERROR]    {err}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        width, height = parse_viewport(args.viewport)
        url = validate_url(args.url, allow_remote=args.allow_remote)
    except (argparse.ArgumentTypeError, ValueError) as exc:
        emit({"status": "FAIL", "error": str(exc)}, args.json)
        return 2

    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        emit(
            {
                "status": "FAIL",
                "error": (
                    "Python package 'playwright' is not installed. "
                    "Install it with: pip install playwright && playwright install chromium"
                ),
            },
            args.json,
        )
        return 2

    console_errors: list[str] = []
    page_errors: list[str] = []
    screenshot_path: str | None = None
    screenshot_bytes = 0
    http_status: int | None = None
    title = ""

    try:
        with sync_playwright() as pw:
            launch_kwargs: dict[str, Any] = {"headless": True}
            if args.executable_path:
                launch_kwargs["executable_path"] = args.executable_path
            browser = pw.chromium.launch(**launch_kwargs)
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            response = page.goto(url, wait_until=args.wait_until, timeout=args.timeout)
            http_status = response.status if response is not None else None
            title = page.title()

            if args.screenshot:
                out = Path(args.screenshot)
                out.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(out), full_page=True)
                screenshot_path = str(out)
                screenshot_bytes = out.stat().st_size if out.is_file() else 0

            browser.close()
    except Exception as exc:  # noqa: BLE001
        emit({"status": "FAIL", "url": url, "error": str(exc)}, args.json)
        return 1

    ok = (
        (http_status is not None and http_status < 400)
        and not console_errors
        and not page_errors
        and (args.screenshot is None or screenshot_bytes > 0)
    )
    report: dict[str, Any] = {
        "status": "PASS" if ok else "FAIL",
        "url": url,
        "viewport": f"{width}x{height}",
        "http_status": http_status,
        "title": title,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "screenshot": screenshot_path,
        "screenshot_bytes": screenshot_bytes,
    }
    emit(report, args.json)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
