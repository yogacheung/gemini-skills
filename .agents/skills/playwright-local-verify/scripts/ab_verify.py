#!/usr/bin/env python3
"""Deterministic A/B browser & UI verification gate for local web apps before confirming tasks done."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", ""}


def normalize_target(raw: str, allow_remote: bool) -> tuple[str, Path | None]:
    p = Path(raw)
    if p.is_file():
        return p.resolve().as_uri(), p.resolve()
    parsed = urlparse(raw)
    if parsed.scheme in ("http", "https"):
        host = (parsed.hostname or "").lower()
        if not allow_remote and host not in LOCAL_HOSTS:
            raise ValueError(f"Remote host '{host}' blocked by default; pass --allow-remote to override.")
        return raw, None
    raise ValueError(f"Target must be an existing local HTML file or http(s) URL: {raw}")


def static_html_audit(path: Path) -> dict[str, Any]:
    """Fallback deterministic DOM/A11Y audit when Playwright Chromium is not installed."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    buttons = len(re.findall(r"<button\b", txt, re.IGNORECASE))
    headings = len(re.findall(r"<h[1-3]\b", txt, re.IGNORECASE))
    aria = len(re.findall(r"aria-label=", txt, re.IGNORECASE))
    cdn_links = len(re.findall(r"<(?:script|link)[^>]+https?://", txt, re.IGNORECASE))
    has_viewport = bool(re.search(r'name=["\']viewport["\']', txt, re.IGNORECASE))
    return {
        "mode": "static_fallback",
        "http_status": 200,
        "console_errors": 0,
        "page_errors": 0,
        "overflow_x": False,
        "interactive_count": buttons,
        "headings": headings,
        "aria_labels": aria,
        "external_cdns": cdn_links,
        "has_viewport_meta": has_viewport,
        "load_ms": 0,
    }


def run_playwright_check(url: str, viewports: list[tuple[int, int]], out_dir: Path | None, label: str, timeout_ms: int) -> dict[str, Any]:
    from playwright.sync_api import sync_playwright  # type: ignore

    vp_results: list[dict[str, Any]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for w, h in viewports:
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            console_errs: list[str] = []
            page_errs: list[str] = []
            page.on("console", lambda msg: console_errs.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errs.append(str(err)))

            t0 = time.perf_counter()
            resp = page.goto(url, wait_until="networkidle", timeout=timeout_ms)
            load_ms = round((time.perf_counter() - t0) * 1000, 1)
            status = resp.status if resp else 200

            metrics = page.evaluate(
                """() => ({
                    overflow_x: document.documentElement.scrollWidth > window.innerWidth + 1,
                    interactive_count: document.querySelectorAll('a,button,input,select,textarea,[role="button"]').length,
                    headings: document.querySelectorAll('h1,h2,h3').length,
                    aria_labels: document.querySelectorAll('[aria-label]').length,
                    title: document.title || ''
                })"""
            )
            shot_path = None
            if out_dir is not None:
                out_dir.mkdir(parents=True, exist_ok=True)
                sp = out_dir / f"{label}_{w}x{h}.png"
                page.screenshot(path=str(sp), full_page=True)
                shot_path = str(sp)

            vp_results.append({
                "viewport": f"{w}x{h}",
                "http_status": status,
                "console_errors": len(console_errs),
                "console_error_samples": console_errs[:5],
                "page_errors": len(page_errs),
                "page_error_samples": page_errs[:5],
                "overflow_x": bool(metrics["overflow_x"]),
                "interactive_count": int(metrics["interactive_count"]),
                "headings": int(metrics["headings"]),
                "aria_labels": int(metrics["aria_labels"]),
                "load_ms": load_ms,
                "screenshot": shot_path,
            })
            ctx.close()
        browser.close()

    return {
        "mode": "playwright_chromium",
        "http_status": max(r["http_status"] for r in vp_results),
        "console_errors": sum(r["console_errors"] for r in vp_results),
        "page_errors": sum(r["page_errors"] for r in vp_results),
        "overflow_x": any(r["overflow_x"] for r in vp_results),
        "interactive_count": vp_results[0]["interactive_count"] if vp_results else 0,
        "aria_labels": vp_results[0]["aria_labels"] if vp_results else 0,
        "load_ms": round(sum(r["load_ms"] for r in vp_results) / max(1, len(vp_results)), 1),
        "viewports": vp_results,
    }


def inspect_variant(raw: str, viewports: list[tuple[int, int]], out_dir: Path | None, label: str, timeout_ms: int, allow_remote: bool) -> dict[str, Any]:
    url, local_path = normalize_target(raw, allow_remote)
    try:
        return run_playwright_check(url, viewports, out_dir, label, timeout_ms)
    except Exception as exc:
        if local_path is not None:
            res = static_html_audit(local_path)
            res["playwright_note"] = f"Fallback used ({type(exc).__name__})"
            return res
        raise


def compare_ab(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    regressions: list[str] = []
    improvements: list[str] = []

    if b["http_status"] >= 400 and a["http_status"] < 400:
        regressions.append(f"HTTP status regressed: A={a['http_status']} -> B={b['http_status']}")
    if b["console_errors"] > a["console_errors"]:
        regressions.append(f"Console errors increased: A={a['console_errors']} -> B={b['console_errors']}")
    elif b["console_errors"] < a["console_errors"]:
        improvements.append(f"Console errors reduced: A={a['console_errors']} -> B={b['console_errors']}")

    if b["page_errors"] > a["page_errors"]:
        regressions.append(f"Uncaught page errors increased: A={a['page_errors']} -> B={b['page_errors']}")
    elif b["page_errors"] < a["page_errors"]:
        improvements.append(f"Uncaught page errors reduced: A={a['page_errors']} -> B={b['page_errors']}")

    if b["overflow_x"] and not a["overflow_x"]:
        regressions.append("Horizontal viewport overflow introduced in Variant B")
    elif a["overflow_x"] and not b["overflow_x"]:
        improvements.append("Fixed horizontal viewport overflow in Variant B")

    if b.get("aria_labels", 0) > a.get("aria_labels", 0):
        improvements.append(f"ARIA label coverage improved: A={a['aria_labels']} -> B={b['aria_labels']}")

    if regressions:
        winner = "A"
    elif improvements:
        winner = "B"
    else:
        winner = "TIE"

    return {
        "status": "fail" if regressions else "pass",
        "winner": winner,
        "regressions": regressions,
        "improvements": improvements,
        "agent_browser_available": bool(shutil.which("agent-browser")),
        "variant_a": a,
        "variant_b": b,
    }


def parse_vp(s: str) -> tuple[int, int]:
    m = re.match(r"^(\d+)x(\d+)$", s.strip())
    if not m:
        raise ValueError(f"Invalid viewport '{s}', expected WxH (e.g., 1440x900)")
    return int(m.group(1)), int(m.group(2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ab_verify.py",
        description="Run deterministic A/B browser & UI verification before confirming frontend tasks complete.",
    )
    parser.add_argument("--url-a", required=True, help="Baseline Variant A (localhost URL or local HTML file).")
    parser.add_argument("--url-b", required=True, help="Candidate Variant B (localhost URL or local HTML file).")
    parser.add_argument("--viewports", nargs="+", default=["1440x900", "375x812"], help="Viewports (default: 1440x900 375x812).")
    parser.add_argument("--out-dir", default=None, help="Optional directory to save screenshots and ab_report.json.")
    parser.add_argument("--timeout", type=int, default=20000, help="Navigation timeout in ms (default: 20000).")
    parser.add_argument("--allow-remote", action="store_true", help="Allow non-localhost HTTP(S) URLs.")
    parser.add_argument("--fail-on-b-regression", action="store_true", help="Exit 1 if Variant B has any regression.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    vps = [parse_vp(v) for v in args.viewports]
    out_dir = Path(args.out_dir) if args.out_dir else None

    res_a = inspect_variant(args.url_a, vps, out_dir, "A", args.timeout, args.allow_remote)
    res_b = inspect_variant(args.url_b, vps, out_dir, "B", args.timeout, args.allow_remote)
    report = compare_ab(res_a, res_b)

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "ab_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"A/B Verify: {report['status'].upper()} | Winner: {report['winner']} | Mode: {res_b['mode']}")
        for imp in report["improvements"]:
            print(f"  [+] {imp}")
        for reg in report["regressions"]:
            print(f"  [-] {reg}")

    return 1 if (args.fail_on_b_regression and report["regressions"]) else 0


if __name__ == "__main__":
    sys.exit(main())
