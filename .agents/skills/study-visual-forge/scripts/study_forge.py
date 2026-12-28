#!/usr/bin/env python3
"""Deterministic CLI for Study Visual Forge: init, audit, render (Mind Map, Flash Cards, Cheat Sheet), and Anki export."""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "resources" / "study_studio_template.html"
VALID_DIFFICULTIES = {"easy", "medium", "hard"}


def _text(val: Any) -> str:
    if isinstance(val, dict):
        return str(val.get("en") or next(iter(val.values()), ""))
    return str(val or "")


def build_preset(topic: str, preset: str) -> dict[str, Any]:
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-") or "study-pack"
    if preset == "stem":
        return {
            "schema_version": "1.0",
            "id": slug,
            "title": {"en": topic, "zh": f"{topic} 學習視覺包"},
            "subtitle": {"en": "Mind map, active-recall flashcards, and print-ready STEM cheat sheet", "zh": "心智圖、主動回憶閃卡與 STEM 速查表"},
            "mindmap": {
                "id": "root",
                "label": {"en": topic, "zh": topic},
                "icon": "🔬",
                "note": {"en": "Core scientific principles and applications.", "zh": "核心科學原理與實務應用。"},
                "children": [
                    {
                        "id": "laws",
                        "label": {"en": "Core Laws", "zh": "核心定律"},
                        "color": "#38bdf8",
                        "icon": "📐",
                        "children": [
                            {"id": "l1", "label": {"en": "Conservation", "zh": "守恆定律"}, "note": {"en": "Energy and mass are conserved in closed systems.", "zh": "封閉系統中的能量與質量守恆。"}},
                            {"id": "l2", "label": {"en": "Feedback Loops", "zh": "回饋迴路"}, "note": {"en": "Negative feedback stabilizes; positive feedback amplifies.", "zh": "負回饋穩定系統，正回饋放大變化。"}},
                        ],
                    },
                    {
                        "id": "experiments",
                        "label": {"en": "Lab Verification", "zh": "實驗驗證"},
                        "color": "#4ade80",
                        "icon": "🧪",
                        "children": [
                            {"id": "e1", "label": {"en": "Control Variable", "zh": "控制變因"}, "note": {"en": "Change one independent variable per trial.", "zh": "每次實驗僅改變單一操作變因。"}},
                        ],
                    },
                ],
            },
            "flashcards": [
                {
                    "id": "fc-01",
                    "tag": "Fundamentals",
                    "difficulty": "easy",
                    "front": {"en": "Why must a controlled experiment change only one independent variable at a time?", "zh": "為什麼控制實驗一次只能改變一個操作變因？"},
                    "back": {"en": "So observed changes in the dependent variable can be attributed to a single cause.", "zh": "如此才能確認應變變因的變化是由單一原因所造成。"},
                    "hint": {"en": "Isolating cause and effect", "zh": "隔離因果關係"},
                },
                {
                    "id": "fc-02",
                    "tag": "Systems",
                    "difficulty": "medium",
                    "front": {"en": "How does negative feedback differ from positive feedback?", "zh": "負回饋與正回饋有何不同？"},
                    "back": {"en": "Negative feedback opposes deviation to restore equilibrium; positive feedback amplifies change.", "zh": "負回饋抑制偏差以維持平衡；正回饋則會持續放大變化。"},
                    "hint": {"en": "Thermostat vs. snowball", "zh": "恆溫器 vs. 滾雪球"},
                },
            ],
            "cheatsheet": [
                {
                    "id": "cs-method",
                    "category": {"en": "Scientific Method", "zh": "科學方法速查"},
                    "color": "#38bdf8",
                    "items": [
                        {"term": "Hypothesis", "detail": {"en": "Falsifiable prediction linking cause and measurable outcome.", "zh": "可證偽的因果預測與可量測結果。"}},
                        {"term": "Control Group", "detail": {"en": "Baseline condition without experimental treatment.", "zh": "未施加實驗處理的對照基準組。"}},
                    ],
                },
                {
                    "id": "cs-units",
                    "category": {"en": "SI Units & Checks", "zh": "國際單位與檢核"},
                    "color": "#4ade80",
                    "items": [
                        {"term": "Dimensional Check", "detail": {"en": "Verify units match on both sides of every equation.", "zh": "檢查等號兩側的物理單位是否一致。"}, "code": "F = m * a  (N = kg * m/s^2)"},
                    ],
                },
            ],
        }

    if preset == "business":
        return {
            "schema_version": "1.0",
            "id": slug,
            "title": {"en": topic, "zh": f"{topic} 商業策略視覺包"},
            "subtitle": {"en": "Mind map, active-recall flashcards, and executive cheat sheet", "zh": "心智圖、主動回憶閃卡與決策速查表"},
            "mindmap": {
                "id": "root",
                "label": {"en": topic, "zh": topic},
                "icon": "📊",
                "note": {"en": "Core growth, unit economics, and execution pillars.", "zh": "核心成長、單位經濟與執行支柱。"},
                "children": [
                    {
                        "id": "econ",
                        "label": {"en": "Unit Economics", "zh": "單位經濟"},
                        "color": "#f59e0b",
                        "icon": "💰",
                        "children": [
                            {"id": "ec1", "label": {"en": "LTV : CAC >= 3:1", "zh": "LTV : CAC >= 3:1"}, "note": {"en": "Healthy customer lifetime value to acquisition cost ratio.", "zh": "健康的顧客終身價值與獲客成本比。"}},
                        ],
                    },
                    {
                        "id": "ops",
                        "label": {"en": "Execution Cadence", "zh": "執行節奏"},
                        "color": "#38bdf8",
                        "icon": "🧭",
                        "children": [
                            {"id": "op1", "label": {"en": "Weekly KPI Review", "zh": "每週 KPI 檢視"}, "note": {"en": "Track leading indicators, not just lagging revenue.", "zh": "追蹤領先指標，而非只看滯後營收。"}},
                        ],
                    },
                ],
            },
            "flashcards": [
                {
                    "id": "fc-01",
                    "tag": "Metrics",
                    "difficulty": "easy",
                    "front": {"en": "What is a healthy SaaS / education LTV:CAC benchmark?", "zh": "健康的 LTV:CAC 基準比值為何？"},
                    "back": {"en": "3:1 or higher, with CAC payback ideally under 12 months.", "zh": "3:1 或以上，且 CAC 回收期理想上低於 12 個月。"},
                    "hint": {"en": "Three times acquisition cost", "zh": "獲客成本的三倍"},
                },
            ],
            "cheatsheet": [
                {
                    "id": "cs-kpis",
                    "category": {"en": "Core Formulas", "zh": "核心指標公式"},
                    "color": "#f59e0b",
                    "items": [
                        {"term": "Gross Margin", "detail": {"en": "Revenue minus COGS divided by Revenue.", "zh": "（營收 − 銷貨成本）÷ 營收。"}, "code": "(Revenue - COGS) / Revenue"},
                        {"term": "CAC Payback", "detail": {"en": "Months required to recover customer acquisition cost.", "zh": "回收單一客戶獲客成本所需月數。"}, "code": "CAC / (ARPU * GrossMargin)"},
                    ],
                },
            ],
        }

    # Default: software
    return {
        "schema_version": "1.0",
        "id": slug,
        "title": {"en": topic, "zh": f"{topic} 技術視覺學習包"},
        "subtitle": {"en": "Interactive Mind Map, 3D Flash Cards, and Printable Cheat Sheet", "zh": "互動式心智圖、3D 翻轉閃卡與可列印速查表"},
        "mindmap": {
            "id": "root",
            "label": {"en": topic, "zh": topic},
            "icon": "🌐",
            "note": {"en": "Architecture, contracts, and reliability patterns.", "zh": "系統架構、介面契約與可靠性模式。"},
            "children": [
                {
                    "id": "contracts",
                    "label": {"en": "API Contracts", "zh": "API 契約"},
                    "color": "#38bdf8",
                    "icon": "⚡",
                    "note": {"en": "Typed requests, responses, and status codes.", "zh": "強型別請求、回應與狀態碼規範。"},
                    "children": [
                        {"id": "c1", "label": {"en": "Idempotency Keys", "zh": "冪等鍵機制"}, "note": {"en": "Safely retry writes without duplicate side effects.", "zh": "安全重試寫入且不造成重複副作用。"}},
                        {"id": "c2", "label": {"en": "Pagination", "zh": "分頁策略"}, "note": {"en": "Prefer cursor pagination for large live feeds.", "zh": "大型即時列表優先採用游標分頁。"}},
                    ],
                },
                {
                    "id": "resilience",
                    "label": {"en": "Resilience", "zh": "高可用韌性"},
                    "color": "#4ade80",
                    "icon": "🛡",
                    "note": {"en": "Protect systems from overload and cascading failures.", "zh": "保護系統免於過載與骨牌效應故障。"},
                    "children": [
                        {"id": "r1", "label": {"en": "Rate Limiting", "zh": "限流保護"}, "note": {"en": "Return HTTP 429 with Retry-After header.", "zh": "超量時回傳 HTTP 429 與 Retry-After 標頭。"}},
                        {"id": "r2", "label": {"en": "Circuit Breaker", "zh": "斷路器模式"}, "note": {"en": "Fail fast when downstream latency spikes.", "zh": "下游延遲飆升時快速降級失敗。"}},
                    ],
                },
            ],
        },
        "flashcards": [
            {
                "id": "fc-01",
                "tag": "HTTP",
                "difficulty": "easy",
                "front": {"en": "What is the difference between 401 Unauthorized and 403 Forbidden?", "zh": "HTTP 401 與 403 有何差別？"},
                "back": {"en": "401 means unauthenticated (missing or invalid credentials); 403 means authenticated but lacking permission.", "zh": "401 代表未驗證身分；403 代表已驗證身分但權限不足。"},
                "hint": {"en": "Who are you vs. Are you allowed?", "zh": "你是誰 vs. 你有權限嗎？"},
            },
            {
                "id": "fc-02",
                "tag": "Resilience",
                "difficulty": "medium",
                "front": {"en": "Why use an Idempotency-Key header on POST payment or booking endpoints?", "zh": "為什麼在付款或預約 POST 端點使用 Idempotency-Key？"},
                "back": {"en": "So client retries after a network timeout return the original result instead of charging or creating twice.", "zh": "讓網路逾時後的重試回傳原結果，避免重複扣款或重複建單。"},
                "hint": {"en": "Safe retries on non-idempotent POST", "zh": "讓非冪等 POST 可安全重試"},
            },
        ],
        "cheatsheet": [
            {
                "id": "cs-status",
                "category": {"en": "HTTP Status Codes", "zh": "HTTP 狀態碼速查"},
                "color": "#38bdf8",
                "items": [
                    {"term": "200 / 201 / 204", "detail": {"en": "OK / Created / No Content", "zh": "成功 / 已建立 / 無內容"}, "code": "201 Created + Location header"},
                    {"term": "400 / 401 / 403 / 404", "detail": {"en": "Bad Request / Unauth / Forbidden / Not Found", "zh": "請求錯誤 / 未登入 / 無權限 / 找不到"}},
                    {"term": "429 / 503", "detail": {"en": "Too Many Requests / Service Unavailable", "zh": "限流 / 服務暫時不可用"}, "code": "Retry-After: 5"},
                ],
            },
            {
                "id": "cs-patterns",
                "category": {"en": "Reliability Patterns", "zh": "可靠性模式速查"},
                "color": "#4ade80",
                "items": [
                    {"term": "Exponential Backoff + Jitter", "detail": {"en": "Avoid thundering herd retries on transient 5xx/429 errors.", "zh": "避免大量客戶端同時重試造成雪崩。"}, "code": "delay = min(cap, base * 2**attempt) + rand()"},
                    {"term": "Cursor Pagination", "detail": {"en": "Stable O(1) paging without skipped rows under concurrent writes.", "zh": "並發寫入下不漏資料的穩定分頁。"}, "code": "GET /items?cursor=eyJpZCI6NDJ9&limit=20"},
                ],
            },
        ],
    }


def audit_pack(pack: dict[str, Any], html_path: Path | None = None) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    node_count = 0

    # 1. Mind map tree check
    mm = pack.get("mindmap")
    if not isinstance(mm, dict) or not _text(mm.get("label")).strip():
        errors.append({"code": "MINDMAP_TREE", "message": "Missing valid 'mindmap' root node with non-empty label."})
    else:
        seen_ids: set[str] = set()
        if len(mm.get("children", [])) < 2:
            errors.append({"code": "MINDMAP_TREE", "message": "Mind map root should have at least 2 top-level branches."})

        def walk(node: dict[str, Any], depth: int) -> None:
            nonlocal node_count
            node_count += 1
            nid = str(node.get("id") or "")
            if not nid:
                errors.append({"code": "MINDMAP_TREE", "message": f"Mind map node at depth {depth} is missing 'id'."})
            elif nid in seen_ids:
                errors.append({"code": "MINDMAP_TREE", "message": f"Duplicate mind map node id '{nid}'."})
            seen_ids.add(nid)
            if not _text(node.get("label")).strip():
                errors.append({"code": "MINDMAP_TREE", "message": f"Mind map node '{nid}' has an empty label."})
            if depth > 5:
                errors.append({"code": "MINDMAP_TREE", "message": f"Mind map node '{nid}' exceeds max readable depth (5)."})
            for child in node.get("children", []) or []:
                if isinstance(child, dict):
                    walk(child, depth + 1)

        walk(mm, 0)

    # 2. Flashcards check
    cards = pack.get("flashcards", [])
    if not isinstance(cards, list) or not cards:
        errors.append({"code": "FLASHCARD_VALID", "message": "Study pack must include at least one flashcard."})
    else:
        card_ids: set[str] = set()
        for idx, c in enumerate(cards, start=1):
            cid = str(c.get("id") or "")
            if not cid:
                errors.append({"code": "FLASHCARD_VALID", "message": f"Flashcard #{idx} is missing 'id'."})
            elif cid in card_ids:
                errors.append({"code": "FLASHCARD_VALID", "message": f"Duplicate flashcard id '{cid}'."})
            card_ids.add(cid)
            if not _text(c.get("front")).strip() or not _text(c.get("back")).strip():
                errors.append({"code": "FLASHCARD_VALID", "message": f"Flashcard '{cid or idx}' must have non-empty 'front' and 'back'."})
            diff = str(c.get("difficulty", "medium")).lower()
            if diff not in VALID_DIFFICULTIES:
                errors.append({"code": "FLASHCARD_VALID", "message": f"Flashcard '{cid}' has invalid difficulty '{diff}'."})

    # 3. Cheat sheet check
    cs = pack.get("cheatsheet", [])
    cs_items = 0
    if not isinstance(cs, list) or not cs:
        errors.append({"code": "CHEATSHEET_VALID", "message": "Study pack must include at least one cheatsheet section."})
    else:
        for idx, sec in enumerate(cs, start=1):
            if not _text(sec.get("category")).strip():
                errors.append({"code": "CHEATSHEET_VALID", "message": f"Cheat sheet section #{idx} is missing 'category'."})
            items = sec.get("items", [])
            if not isinstance(items, list) or not items:
                errors.append({"code": "CHEATSHEET_VALID", "message": f"Cheat sheet section #{idx} has no items."})
            else:
                for it in items:
                    cs_items += 1
                    if not str(it.get("term", "")).strip() or not _text(it.get("detail")).strip():
                        errors.append({"code": "CHEATSHEET_VALID", "message": f"Cheat sheet item in section #{idx} missing term or detail."})

    # 4. Optional HTML zero-CDN & A11Y check
    if html_path is not None:
        raw = html_path.read_text(encoding="utf-8")
        if re.search(r"<(script|link)[^>]+https?://", raw, re.IGNORECASE):
            errors.append({"code": "HTML_CDN", "message": "Rendered HTML contains external http/https CDN links."})
        for token, desc in [
            ("aria-label=", "ARIA labels"),
            ("@media print", "print-to-PDF layout"),
            ("prefers-reduced-motion", "reduced-motion support"),
            ('addEventListener("keydown"', "keyboard shortcuts"),
        ]:
            if token not in raw:
                errors.append({"code": "HTML_A11Y", "message": f"Rendered HTML is missing {desc}."})

    return {
        "status": "pass" if not errors else "fail",
        "mindmap_nodes": node_count,
        "flashcards": len(cards) if isinstance(cards, list) else 0,
        "cheatsheet_items": cs_items,
        "errors": errors,
    }


def render_studio(pack: dict[str, Any], out_path: Path, mode: str) -> None:
    if not TEMPLATE_PATH.is_file():
        raise FileNotFoundError(f"Template not found: {TEMPLATE_PATH}")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    page_title = html.escape(_text(pack.get("title")) or "Study Visual Forge")
    safe_json = json.dumps(pack, ensure_ascii=False).replace("</", "<\\/")
    rendered = (
        template.replace("__PAGE_TITLE__", page_title)
        .replace("__PACK_JSON__", safe_json)
        .replace("__INITIAL_MODE__", mode)
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")


def export_anki_csv(pack: dict[str, Any], out_path: Path) -> int:
    cards = pack.get("flashcards", [])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Front", "Back", "Tags"])
        for c in cards:
            writer.writerow([_text(c.get("front")), _text(c.get("back")), str(c.get("tag", ""))])
    return len(cards)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="study_forge.py",
        description="Scaffold, audit, render (Mind Map, Flash Cards, Cheat Sheet), and export Anki decks.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold a starter study_pack.json.")
    p_init.add_argument("pack", help="Output path for study_pack.json.")
    p_init.add_argument("--topic", default="HTTP & REST APIs", help="Topic title.")
    p_init.add_argument("--preset", choices=["software", "stem", "business"], default="software", help="Starter domain preset.")

    p_audit = sub.add_parser("audit", help="Audit study_pack.json (and optional rendered HTML).")
    p_audit.add_argument("pack", help="Path to study_pack.json.")
    p_audit.add_argument("--html", default=None, help="Optional rendered HTML to verify zero-CDN and A11Y.")
    p_audit.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_render = sub.add_parser("render", help="Render zero-CDN interactive Study Studio HTML.")
    p_render.add_argument("pack", help="Path to study_pack.json.")
    p_render.add_argument("--output", "-o", required=True, help="Output HTML file path.")
    p_render.add_argument("--mode", choices=["all", "mindmap", "flashcards", "cheatsheet"], default="all", help="Studio view mode.")
    p_render.add_argument("--skip-audit", action="store_true", help="Skip pre-render audit.")

    p_anki = sub.add_parser("export-anki", help="Export flashcards to an Anki-compatible CSV file.")
    p_anki.add_argument("pack", help="Path to study_pack.json.")
    p_anki.add_argument("--output", "-o", required=True, help="Output CSV path.")

    args = parser.parse_args(argv)

    if args.cmd == "init":
        data = build_preset(args.topic, args.preset)
        out = Path(args.pack)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Initialized {args.preset} study pack -> {out}")
        return 0

    pack_path = Path(args.pack)
    if not pack_path.is_file():
        print(f"Error: study pack not found: {pack_path}", file=sys.stderr)
        return 2
    pack = json.loads(pack_path.read_text(encoding="utf-8"))

    if args.cmd == "audit":
        report = audit_pack(pack, Path(args.html) if args.html else None)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"Status: {report['status'].upper()} (nodes={report['mindmap_nodes']}, cards={report['flashcards']}, cheatsheet_items={report['cheatsheet_items']})")
            for err in report["errors"]:
                print(f"  [ERROR] ({err['code']}) {err['message']}")
        return 0 if report["status"] == "pass" else 1

    if args.cmd == "render":
        if not args.skip_audit:
            report = audit_pack(pack)
            if report["status"] != "pass":
                print("Audit failed; fix study pack errors before rendering:", file=sys.stderr)
                for err in report["errors"]:
                    print(f"  [ERROR] ({err['code']}) {err['message']}", file=sys.stderr)
                return 1
        render_studio(pack, Path(args.output), args.mode)
        print(f"Rendered Study Visual Studio ({args.mode}) -> {args.output}")
        return 0

    if args.cmd == "export-anki":
        count = export_anki_csv(pack, Path(args.output))
        print(f"Exported {count} flashcards to Anki CSV -> {args.output}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
