#!/usr/bin/env python3
"""Deterministic CLI for Kinetic System Forge: init, audit, and render isometric machines."""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

COS30 = math.cos(math.pi / 6.0)
SIN30 = 0.5
TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "resources" / "machine_studio_template.html"
BUILTIN_KINDS = {"hopper", "feeder", "valve", "gate", "chute", "box"}
VALID_PRIMITIVES = {
    "prism", "cylinder", "disc_stack", "dial", "beacon",
    "arrow", "hazard_band", "dome", "fin_array", "ring", "bar_meter",
}


def build_archetype(archetype: str, title: str | None) -> dict[str, Any]:
    if archetype == "lru-cache":
        bp: dict[str, Any] = {
            "schema_version": "1.0",
            "id": "lru-cache-rail",
            "figure": "FIG. 02",
            "title": {"en": title or "LRU Cache Sliding Rail", "zh": "LRU 快取滑軌機構"},
            "subtitle": {"en": "Hits slide to front; misses evict the tail carriage", "zh": "命中移至最前端；未命中則淘汰尾端滑塊"},
            "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 230, "scale": 28},
            "initial_state": {"entries": 3, "capacity": 4, "hits": 0, "evictions": 0},
            "metrics": [
                {"key": "entries", "label": {"en": "Cached", "zh": "已快取"}, "unit": "/4"},
                {"key": "hits", "label": {"en": "Hits", "zh": "命中"}, "unit": ""},
                {"key": "evictions", "label": {"en": "Evictions", "zh": "淘汰"}, "unit": ""},
            ],
            "parts": [
                {"id": "intake_gate", "kind": "valve", "x": -5.2, "y": -0.8, "z": 0.0, "w": 1.8, "d": 1.8, "h": 1.8, "palette": "cobalt",
                 "label": {"en": "Lookup Gate", "zh": "查詢閘門"}, "role": {"en": "Receives incoming key lookups and routes to the rail.", "zh": "接收鍵值查詢並導向快取滑軌。"}},
                {"id": "mru_rail", "kind": "hopper", "x": -1.4, "y": -1.2, "z": 0.0, "w": 3.0, "d": 2.4, "h": 2.6, "palette": "brass",
                 "label": {"en": "MRU Carousel", "zh": "MRU 滑軌槽"}, "role": {"en": "Holds active cache slots ordered by recency.", "zh": "依最近使用順序保存活躍快取槽。"}, "fill_state_key": "entries", "fill_max": 4},
                {"id": "evict_chute", "kind": "chute", "x": 3.2, "y": 1.8, "z": 0.0, "w": 2.0, "d": 1.8, "h": 1.5, "palette": "coral",
                 "label": {"en": "Eviction Chute", "zh": "尾端淘汰槽"}, "role": {"en": "Drops the least-recently-used entry when capacity is full.", "zh": "容量滿時排出最久未使用的條目。"}},
            ],
            "conduits": [
                {"id": "hit_pipe", "from_part": "intake_gate", "to_part": "mru_rail", "color": "#38bdf8", "label": {"en": "Cache Lookup", "zh": "快取查詢"}},
                {"id": "evict_pipe", "from_part": "mru_rail", "to_part": "evict_chute", "color": "#fb7185", "label": {"en": "LRU Evict", "zh": "尾端淘汰"}},
            ],
            "triggers": [
                {"id": "cache_hit", "label": {"en": "Cache Hit", "zh": "快取命中"}, "style": "primary",
                 "effect": {"type": "increment_clamped", "state_key": "hits", "delta": 1, "max": 99, "conduit": "hit_pipe"}},
                {"id": "insert_miss", "label": {"en": "Insert / Evict", "zh": "寫入 / 淘汰"}, "style": "warn",
                 "effect": {"type": "increment_clamped", "state_key": "evictions", "delta": 1, "max": 99, "conduit": "evict_pipe"}},
            ],
            "scenarios": [
                {"id": "hot_loop", "label": {"en": "Hot Read Burst", "zh": "熱點讀取"}, "actions": ["cache_hit", "cache_hit", "insert_miss"]},
            ],
            "steps": [
                {"title": {"en": "1. Key Lookup", "zh": "1. 鍵值查詢"}, "caption": {"en": "Lookup gate checks the MRU carousel for an existing slot.", "zh": "查詢閘門檢查 MRU 滑軌槽是否已有該鍵值。"}, "highlight_parts": ["intake_gate", "mru_rail"], "action": "cache_hit"},
                {"title": {"en": "2. Tail Eviction", "zh": "2. 尾端淘汰"}, "caption": {"en": "When full, a new key pushes the oldest block into the eviction chute.", "zh": "當容量已滿，新鍵值會將最舊區塊推入淘汰槽。"}, "highlight_parts": ["mru_rail", "evict_chute"], "action": "insert_miss"},
            ],
        }
        return bp

    if archetype == "message-queue":
        return {
            "schema_version": "1.0",
            "id": "message-queue-sorter",
            "figure": "FIG. 03",
            "title": {"en": title or "FIFO Message Queue Conveyor", "zh": "FIFO 訊息佇列輸送機"},
            "subtitle": {"en": "Decoupled producer hopper, buffer belt, and worker consumer", "zh": "解耦生產者料斗、緩衝輸送帶與消費者工作站"},
            "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 230, "scale": 28},
            "initial_state": {"queued": 2, "capacity": 8, "processed": 0, "dropped": 0},
            "metrics": [
                {"key": "queued", "label": {"en": "Queued", "zh": "排隊中"}, "unit": "/8"},
                {"key": "processed", "label": {"en": "Processed", "zh": "已處理"}, "unit": ""},
                {"key": "dropped", "label": {"en": "DLQ", "zh": "死信"}, "unit": ""},
            ],
            "parts": [
                {"id": "producer", "kind": "valve", "x": -5.2, "y": -1.2, "z": 0.0, "w": 1.8, "d": 1.8, "h": 2.0, "palette": "cobalt",
                 "label": {"en": "Producer Gate", "zh": "生產者閘口"}, "role": {"en": "Enqueues incoming job envelopes onto the staging belt.", "zh": "將任務封包送入緩衝輸送帶。"}},
                {"id": "buffer_belt", "kind": "hopper", "x": -1.4, "y": -1.2, "z": 0.0, "w": 3.0, "d": 2.4, "h": 2.5, "palette": "brass",
                 "label": {"en": "Queue Buffer", "zh": "佇列緩衝槽"}, "role": {"en": "Absorbs burst load in strict FIFO order.", "zh": "依嚴格先進先出順序吸收突發流量。"}, "fill_state_key": "queued", "fill_max": 8},
                {"id": "worker", "kind": "gate", "x": 3.2, "y": 1.6, "z": 0.0, "w": 2.0, "d": 1.8, "h": 2.0, "palette": "teal",
                 "label": {"en": "Worker Arm", "zh": "消費工作站"}, "role": {"en": "Pulls and acknowledges one message per cycle.", "zh": "每個週期拉取並確認一筆訊息。"}},
            ],
            "conduits": [
                {"id": "enqueue_pipe", "from_part": "producer", "to_part": "buffer_belt", "color": "#38bdf8", "label": {"en": "Enqueue", "zh": "入隊"}},
                {"id": "dequeue_pipe", "from_part": "buffer_belt", "to_part": "worker", "color": "#2dd4bf", "label": {"en": "Dequeue", "zh": "出隊"}},
            ],
            "triggers": [
                {"id": "enqueue", "label": {"en": "Enqueue Job", "zh": "送入任務"}, "style": "primary",
                 "effect": {"type": "increment_clamped", "state_key": "queued", "delta": 1, "max": 8, "conduit": "enqueue_pipe"}},
                {"id": "consume", "label": {"en": "Consume Job", "zh": "消費任務"}, "style": "warn",
                 "effect": {"type": "consume_or_reject", "state_key": "queued", "cost": 1, "on_ok": "processed", "on_fail": "dropped", "conduit_ok": "dequeue_pipe", "conduit_fail": "enqueue_pipe"}},
            ],
            "scenarios": [
                {"id": "drain", "label": {"en": "Spike & Drain", "zh": "尖峰與消化"}, "actions": ["enqueue", "enqueue", "consume", "consume"]},
            ],
            "steps": [
                {"title": {"en": "1. Producer Enqueue", "zh": "1. 生產者入隊"}, "caption": {"en": "Incoming events land safely in the FIFO buffer.", "zh": "外部事件安全進入 FIFO 緩衝槽。"}, "highlight_parts": ["producer", "buffer_belt"], "action": "enqueue"},
                {"title": {"en": "2. Worker Drain", "zh": "2. 工作站消費"}, "caption": {"en": "The worker pulls messages at its own sustainable pace.", "zh": "工作站以自身穩定速率拉取訊息。"}, "highlight_parts": ["buffer_belt", "worker"], "action": "consume"},
            ],
        }

    if archetype == "circuit-breaker":
        return {
            "schema_version": "1.0",
            "id": "circuit-breaker-latch",
            "figure": "FIG. 04",
            "title": {"en": title or "Thermal Circuit Breaker", "zh": "熱能斷路器機構"},
            "subtitle": {"en": "Trips open under downstream faults to protect upstream callers", "zh": "下游故障時自動跳脫以保護上游呼叫端"},
            "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 230, "scale": 28},
            "initial_state": {"heat": 1, "threshold": 4, "tripped": 0, "ok_calls": 0},
            "metrics": [
                {"key": "heat", "label": {"en": "Fault Heat", "zh": "故障熱度"}, "unit": "/4"},
                {"key": "ok_calls", "label": {"en": "OK Calls", "zh": "成功呼叫"}, "unit": ""},
                {"key": "tripped", "label": {"en": "Trips", "zh": "跳脫次數"}, "unit": ""},
            ],
            "parts": [
                {"id": "caller", "kind": "valve", "x": -5.2, "y": -1.2, "z": 0.0, "w": 1.8, "d": 1.8, "h": 1.8, "palette": "cobalt",
                 "label": {"en": "Caller Bus", "zh": "呼叫匯流排"}, "role": {"en": "Sends RPC traffic through the breaker latch.", "zh": "透過斷路器閘門發送 RPC 流量。"}},
                {"id": "thermal_coil", "kind": "hopper", "x": -1.4, "y": -1.2, "z": 0.0, "w": 2.8, "d": 2.4, "h": 2.8, "palette": "amber",
                 "label": {"en": "Thermal Coil", "zh": "熱能感測線圈"}, "role": {"en": "Accumulates failure heat until the trip threshold.", "zh": "累積失敗熱度直到觸發跳脫門檻。"}, "fill_state_key": "heat", "fill_max": 4},
                {"id": "fallback", "kind": "gate", "x": 3.2, "y": 1.8, "z": 0.0, "w": 2.0, "d": 1.8, "h": 1.6, "palette": "teal",
                 "label": {"en": "Fallback Path", "zh": "降級備援路徑"}, "role": {"en": "Returns fast degraded responses while breaker is open.", "zh": "斷路器開啟時快速回傳降級結果。"}},
            ],
            "conduits": [
                {"id": "main_bus", "from_part": "caller", "to_part": "thermal_coil", "color": "#f59e0b", "label": {"en": "Primary Bus", "zh": "主通道"}},
                {"id": "fallback_bus", "from_part": "thermal_coil", "to_part": "fallback", "color": "#2dd4bf", "label": {"en": "Fallback", "zh": "備援通道"}},
            ],
            "triggers": [
                {"id": "inject_fault", "label": {"en": "Inject Fault", "zh": "注入故障"}, "style": "danger",
                 "effect": {"type": "increment_clamped", "state_key": "heat", "delta": 1, "max": 4, "conduit": "main_bus"}},
                {"id": "cool_reset", "label": {"en": "Cool & Probe", "zh": "冷卻探測"}, "style": "primary",
                 "effect": {"type": "consume_or_reject", "state_key": "heat", "cost": 1, "on_ok": "ok_calls", "on_fail": "tripped", "conduit_ok": "fallback_bus", "conduit_fail": "main_bus"}},
            ],
            "scenarios": [
                {"id": "fault_storm", "label": {"en": "Fault Storm", "zh": "故障風暴"}, "actions": ["inject_fault", "inject_fault", "inject_fault", "cool_reset"]},
            ],
            "steps": [
                {"title": {"en": "1. Fault Heating", "zh": "1. 故障升溫"}, "caption": {"en": "Repeated downstream timeouts heat the thermal coil.", "zh": "連續下游逾時使熱能線圈升溫。"}, "highlight_parts": ["caller", "thermal_coil"], "action": "inject_fault"},
                {"title": {"en": "2. Fallback & Cooldown", "zh": "2. 降級與冷卻"}, "caption": {"en": "Traffic diverts to fallback while the coil cools for a half-open probe.", "zh": "流量轉往備援路徑，等待線圈冷卻進行半開探測。"}, "highlight_parts": ["thermal_coil", "fallback"], "action": "cool_reset"},
            ],
        }

    if archetype == "solar-microgrid":
        return {
            "schema_version": "1.0",
            "id": "solar-microgrid-flow",
            "figure": "FIG. 05 · ENERGY",
            "title": {"en": title or "Solar Microgrid & Battery Storage", "zh": "太陽能微電網與儲能系統"},
            "subtitle": {"en": "Photovoltaic capture, MPPT conversion, lithium battery buffering, and smart grid dispatch", "zh": "光電採集、MPPT 轉換、鋰電池儲能與智慧電網調度"},
            "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 270, "scale": 25},
            "initial_state": {"sun_kw": 4, "battery_kwh": 3, "grid_delivered": 0, "outages": 0},
            "metrics": [
                {"key": "sun_kw", "label": {"en": "Solar Input", "zh": "太陽能輸入"}, "unit": "kW"},
                {"key": "battery_kwh", "label": {"en": "Battery", "zh": "電池電量"}, "unit": "/6"},
                {"key": "grid_delivered", "label": {"en": "Grid Served", "zh": "電網供電"}, "unit": ""},
            ],
            "custom_parts": {
                "solar_array": {
                    "icon": "☀",
                    "primitives": [
                        {"type": "prism", "u": 0.0, "v": 0.0, "k": 0.0, "du": 1.0, "dv": 1.0, "dk": 0.2, "palette": "slate"},
                        {"type": "fin_array", "u": 0.06, "v": 0.08, "k": 0.2, "du": 0.88, "dv": 0.84, "dk": 0.72, "palette": "cobalt", "count": 4},
                        {"type": "beacon", "u": 0.36, "v": 0.36, "k": 0.94, "du": 0.28, "dv": 0.28, "dk": 0.06, "color": "#fbbf24"},
                    ],
                },
                "mppt_inverter": {
                    "icon": "⚡",
                    "primitives": [
                        {"type": "prism", "u": 0.0, "v": 0.0, "k": 0.0, "du": 1.0, "dv": 1.0, "dk": 0.82, "palette": "steel"},
                        {"type": "dial", "u": 0.22, "v": 0.22, "k": 0.84, "du": 0.56, "dv": 0.56, "dk": 0.14, "palette": "copper", "state_key": "sun_kw", "max": 6},
                    ],
                },
                "battery_bank": {
                    "icon": "🔋",
                    "primitives": [
                        {"type": "prism", "u": 0.0, "v": 0.0, "k": 0.0, "du": 1.0, "dv": 1.0, "dk": 0.9, "palette": "emerald"},
                        {"type": "bar_meter", "u": 0.22, "v": 0.0, "k": 0.12, "du": 0.56, "dv": 1.0, "dk": 0.68, "palette": "emerald", "state_key": "battery_kwh", "max": 6},
                        {"type": "ring", "u": 0.15, "v": 0.15, "k": 0.92, "du": 0.7, "dv": 0.7, "dk": 0.08, "palette": "brass"},
                    ],
                },
            },
            "parts": [
                {"id": "pv_array", "kind": "solar_array", "x": -5.6, "y": -1.4, "z": 0.0, "w": 2.2, "d": 2.0, "h": 1.9, "palette": "cobalt",
                 "label": {"en": "Solar PV Array", "zh": "太陽能光電板"}, "role": {"en": "Captures sunlight as DC power across angled photovoltaic fins.", "zh": "透過光電陣列採集太陽能並輸出直流電。"}},
                {"id": "inverter", "kind": "mppt_inverter", "x": -1.8, "y": -1.4, "z": 0.0, "w": 2.0, "d": 2.0, "h": 2.1, "palette": "steel",
                 "label": {"en": "MPPT Inverter", "zh": "MPPT 逆變器"}, "role": {"en": "Regulates voltage and routes energy to battery storage.", "zh": "調節電壓並將電力輸送至儲能電池。"}},
                {"id": "battery", "kind": "battery_bank", "x": 1.6, "y": -1.4, "z": 0.0, "w": 2.2, "d": 2.2, "h": 2.6, "palette": "emerald",
                 "label": {"en": "Battery Bank", "zh": "鋰電池儲能槽"}, "role": {"en": "Stores surplus solar energy for peak evening demand.", "zh": "儲存多餘光電以供應夜間尖峰負載。"}},
                {"id": "grid_load", "kind": "gate", "x": 3.2, "y": 2.4, "z": 0.0, "w": 2.0, "d": 1.8, "h": 1.8, "palette": "teal",
                 "label": {"en": "Smart Grid Load", "zh": "智慧電網負載"}, "role": {"en": "Delivers clean AC power to homes and campus microgrids.", "zh": "向社區與校園微電網輸出穩定交流電。"}},
            ],
            "conduits": [
                {"id": "dc_bus", "from_part": "pv_array", "to_part": "inverter", "color": "#fbbf24", "label": {"en": "DC Solar Bus", "zh": "直流匯流排"}},
                {"id": "charge_line", "from_part": "inverter", "to_part": "battery", "color": "#4ade80", "label": {"en": "Charge Line", "zh": "充電線路"}},
                {"id": "ac_feed", "from_part": "battery", "to_part": "grid_load", "color": "#2dd4bf", "label": {"en": "AC Grid Feed", "zh": "交流供電"}},
            ],
            "triggers": [
                {"id": "harvest_sun", "label": {"en": "Harvest Sun -> Battery", "zh": "採集太陽能充電"}, "style": "primary",
                 "effect": {"type": "transfer", "from_key": "sun_kw", "to_key": "battery_kwh", "amount": 1, "to_max": 6, "conduit_ok": "charge_line", "conduit_fail": "dc_bus"}},
                {"id": "dispatch_grid", "label": {"en": "Dispatch to Grid", "zh": "調度至電網"}, "style": "warn",
                 "effect": {"type": "consume_or_reject", "state_key": "battery_kwh", "cost": 1, "on_ok": "grid_delivered", "on_fail": "outages", "conduit_ok": "ac_feed", "conduit_fail": "charge_line"}},
                {"id": "sunny_noon", "label": {"en": "Peak Sunlight +2", "zh": "正午強光 +2"}, "style": "",
                 "effect": {"type": "increment_clamped", "state_key": "sun_kw", "delta": 2, "max": 6, "conduit": "dc_bus"}},
            ],
            "scenarios": [
                {"id": "day_night", "label": {"en": "Day Charge -> Night Load", "zh": "日間充電 → 夜間供電"}, "actions": ["sunny_noon", "harvest_sun", "harvest_sun", "dispatch_grid", "dispatch_grid"]},
            ],
            "steps": [
                {"title": {"en": "1. Photovoltaic Capture", "zh": "1. 太陽能光電採集"}, "caption": {"en": "Sunlight strikes the PV fins and feeds DC power into the MPPT inverter.", "zh": "陽光照射光電板陣列，將直流電送入 MPPT 逆變器。"}, "highlight_parts": ["pv_array", "inverter"], "action": "sunny_noon"},
                {"title": {"en": "2. Battery Charging", "zh": "2. 電池儲能充電"}, "caption": {"en": "Energy transfers from solar input into the lithium battery bank.", "zh": "電力由光電輸入轉移並儲存至鋰電池組。"}, "highlight_parts": ["inverter", "battery"], "action": "harvest_sun"},
                {"title": {"en": "3. Smart Grid Dispatch", "zh": "3. 智慧電網調度"}, "caption": {"en": "Stored energy dispatches cleanly through the AC gate to power community loads.", "zh": "儲存電力經由交流電閘門穩定輸出至用電端。"}, "highlight_parts": ["battery", "grid_load"], "action": "dispatch_grid"},
            ],
        }

    if archetype == "bio-atp-cycle":
        return {
            "schema_version": "1.0",
            "id": "bio-atp-energy-cycle",
            "figure": "FIG. 06 · BIOLOGY",
            "title": {"en": title or "Cellular ATP Energy Reactor", "zh": "細胞 ATP 能量反應循環"},
            "subtitle": {"en": "Nutrient intake, mitochondrial synthesis dome, ATP energy pool, and cellular work", "zh": "養分攝取、粒線體合成穹頂、ATP 能量池與細胞做功"},
            "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 270, "scale": 25},
            "initial_state": {"glucose": 4, "atp": 2, "work_done": 0, "fatigue": 0},
            "metrics": [
                {"key": "glucose", "label": {"en": "Glucose", "zh": "葡萄糖"}, "unit": "/6"},
                {"key": "atp", "label": {"en": "ATP Pool", "zh": "ATP 能量"}, "unit": "/6"},
                {"key": "work_done", "label": {"en": "Cell Work", "zh": "細胞做功"}, "unit": ""},
            ],
            "custom_parts": {
                "bio_reactor": {
                    "icon": "🧬",
                    "primitives": [
                        {"type": "prism", "u": 0.0, "v": 0.0, "k": 0.0, "du": 1.0, "dv": 1.0, "dk": 0.25, "palette": "slate"},
                        {"type": "ring", "u": 0.05, "v": 0.05, "k": 0.25, "du": 0.9, "dv": 0.9, "dk": 0.12, "palette": "emerald"},
                        {"type": "dome", "u": 0.08, "v": 0.08, "k": 0.3, "du": 0.84, "dv": 0.84, "dk": 0.65, "palette": "violet", "opacity": 0.85},
                    ],
                },
            },
            "parts": [
                {"id": "nutrient_feed", "kind": "feeder", "x": -5.4, "y": -1.4, "z": 1.1, "w": 1.8, "d": 1.8, "h": 1.8, "palette": "emerald",
                 "label": {"en": "Glucose Intake", "zh": "葡萄糖攝取"}, "role": {"en": "Delivers chemical fuel molecules across the cell membrane.", "zh": "將葡萄糖燃料分子輸送進入細胞膜。"}},
                {"id": "mitochondria", "kind": "bio_reactor", "x": -1.6, "y": -1.5, "z": 0.0, "w": 2.6, "d": 2.4, "h": 2.5, "palette": "violet",
                 "label": {"en": "Mitochondria Dome", "zh": "粒線體反應穹頂"}, "role": {"en": "Converts glucose into usable ATP energy carriers.", "zh": "將葡萄糖氧化轉化為細胞可用的 ATP 能量分子。"}},
                {"id": "atp_pool", "kind": "hopper", "x": 2.4, "y": -1.6, "z": 0.0, "w": 2.4, "d": 2.4, "h": 2.7, "palette": "brass",
                 "label": {"en": "ATP Energy Pool", "zh": "ATP 能量儲槽"}, "role": {"en": "Buffers ready-to-spend ATP molecules for muscle and neural activity.", "zh": "儲存隨時可消耗的 ATP 分子以支援肌肉與神經活動。"}, "fill_state_key": "atp", "fill_max": 6},
                {"id": "cell_work", "kind": "gate", "x": 2.6, "y": 2.4, "z": 0.0, "w": 2.0, "d": 1.8, "h": 1.7, "palette": "teal",
                 "label": {"en": "Cellular Work", "zh": "細胞做功輸出"}, "role": {"en": "Spends ATP to drive active transport, synthesis, and motion.", "zh": "消耗 ATP 驅動主動運輸、蛋白質合成與收縮。"}},
            ],
            "conduits": [
                {"id": "glycolysis", "from_part": "nutrient_feed", "to_part": "mitochondria", "color": "#4ade80", "label": {"en": "Glycolysis", "zh": "糖解路徑"}},
                {"id": "atp_synth", "from_part": "mitochondria", "to_part": "atp_pool", "color": "#c084fc", "label": {"en": "ATP Synthesis", "zh": "ATP 合成"}},
                {"id": "hydrolysis", "from_part": "atp_pool", "to_part": "cell_work", "color": "#2dd4bf", "label": {"en": "ATP Hydrolysis", "zh": "ATP 水解做功"}},
            ],
            "triggers": [
                {"id": "synthesize_atp", "label": {"en": "Synthesize ATP", "zh": "合成 ATP"}, "style": "primary",
                 "effect": {"type": "transfer", "from_key": "glucose", "to_key": "atp", "amount": 1, "to_max": 6, "conduit_ok": "atp_synth", "conduit_fail": "glycolysis"}},
                {"id": "perform_work", "label": {"en": "Perform Cell Work", "zh": "執行細胞做功"}, "style": "warn",
                 "effect": {"type": "consume_or_reject", "state_key": "atp", "cost": 1, "on_ok": "work_done", "on_fail": "fatigue", "conduit_ok": "hydrolysis", "conduit_fail": "atp_synth"}},
                {"id": "add_glucose", "label": {"en": "Absorb Glucose +2", "zh": "吸收葡萄糖 +2"}, "style": "",
                 "effect": {"type": "increment_clamped", "state_key": "glucose", "delta": 2, "max": 6, "conduit": "glycolysis"}},
            ],
            "scenarios": [
                {"id": "metabolism", "label": {"en": "Metabolic Burst", "zh": "代謝爆發循環"}, "actions": ["add_glucose", "synthesize_atp", "synthesize_atp", "perform_work", "perform_work"]},
            ],
            "steps": [
                {"title": {"en": "1. Glucose Absorption", "zh": "1. 吸收葡萄糖"}, "caption": {"en": "Nutrients enter through the membrane feeder to supply cellular respiration.", "zh": "養分經由細胞膜攝取器進入，提供呼吸作用燃料。"}, "highlight_parts": ["nutrient_feed", "mitochondria"], "action": "add_glucose"},
                {"title": {"en": "2. Mitochondrial ATP Synthesis", "zh": "2. 粒線體合成 ATP"}, "caption": {"en": "The violet reactor converts glucose into high-energy ATP tokens.", "zh": "紫色粒線體反應穹頂將葡萄糖轉化為高能 ATP 分子。"}, "highlight_parts": ["mitochondria", "atp_pool"], "action": "synthesize_atp"},
                {"title": {"en": "3. ATP Drives Cellular Work", "zh": "3. ATP 驅動細胞做功"}, "caption": {"en": "Hydrolyzing ATP releases energy through the cellular work gate.", "zh": "ATP 水解釋放能量，驅動細胞各項生理運作。"}, "highlight_parts": ["atp_pool", "cell_work"], "action": "perform_work"},
            ],
        }

    if archetype == "supply-chain":
        return {
            "schema_version": "1.0",
            "id": "supply-chain-fulfillment",
            "figure": "FIG. 07 · LOGISTICS",
            "title": {"en": title or "Supply Chain & Inventory Fulfillment", "zh": "供應鏈與倉儲履約系統"},
            "subtitle": {"en": "Factory production, central warehouse stock, dispatch hub, customer delivery, and backorder chute", "zh": "工廠產線、中央倉庫存、調度樞紐、客戶配送與缺貨延遲槽"},
            "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 270, "scale": 25},
            "initial_state": {"stock": 4, "shipped": 0, "backorders": 0},
            "metrics": [
                {"key": "stock", "label": {"en": "Warehouse Stock", "zh": "倉庫庫存"}, "unit": "/6"},
                {"key": "shipped", "label": {"en": "Delivered", "zh": "已送達"}, "unit": ""},
                {"key": "backorders", "label": {"en": "Backorders", "zh": "缺貨訂單"}, "unit": ""},
            ],
            "parts": [
                {"id": "factory", "kind": "valve", "x": -5.4, "y": -1.4, "z": 0.0, "w": 1.9, "d": 1.9, "h": 1.9, "palette": "copper",
                 "label": {"en": "Factory Line", "zh": "製造產線"}, "role": {"en": "Produces finished inventory batches to replenish the central warehouse.", "zh": "製造完成品批次並補充至中央倉儲。"}},
                {"id": "warehouse", "kind": "hopper", "x": -1.5, "y": -1.5, "z": 0.0, "w": 2.8, "d": 2.8, "h": 3.0, "palette": "brass",
                 "label": {"en": "Central Warehouse", "zh": "中央倉儲中心"}, "role": {"en": "Holds safety stock to absorb demand spikes without stockouts.", "zh": "維持安全庫存以應對突發訂單需求。"}, "fill_state_key": "stock", "fill_max": 6},
                {"id": "delivery_gate", "kind": "gate", "x": 3.4, "y": -1.4, "z": 0.0, "w": 1.9, "d": 1.8, "h": 1.8, "palette": "emerald",
                 "label": {"en": "Customer Delivery", "zh": "客戶履約送達"}, "role": {"en": "Dispatches fulfilled orders on time when stock is available.", "zh": "庫存充足時準時出貨並送達客戶。"}},
                {"id": "backorder_chute", "kind": "chute", "x": 2.6, "y": 2.4, "z": 0.0, "w": 2.0, "d": 1.8, "h": 1.5, "palette": "crimson",
                 "label": {"en": "Backorder Queue", "zh": "缺貨待補佇列"}, "role": {"en": "Captures unfulfilled orders when warehouse stock hits zero.", "zh": "當庫存歸零時暫存缺貨訂單並觸發補貨。"}},
            ],
            "conduits": [
                {"id": "replenish_lane", "from_part": "factory", "to_part": "warehouse", "color": "#fdba74", "label": {"en": "Restock Freight", "zh": "補貨貨運"}},
                {"id": "fulfill_lane", "from_part": "warehouse", "to_part": "delivery_gate", "color": "#4ade80", "label": {"en": "Last-Mile Dispatch", "zh": "最後一哩配送"}},
                {"id": "stockout_lane", "from_part": "warehouse", "to_part": "backorder_chute", "color": "#f87171", "label": {"en": "Stockout Escalation", "zh": "缺貨轉單"}},
            ],
            "triggers": [
                {"id": "fulfill_order", "label": {"en": "Fulfill Order", "zh": "履約出貨"}, "style": "primary",
                 "effect": {"type": "consume_or_reject", "state_key": "stock", "cost": 1, "on_ok": "shipped", "on_fail": "backorders", "conduit_ok": "fulfill_lane", "conduit_fail": "stockout_lane"}},
                {"id": "restock_batch", "label": {"en": "Restock +2", "zh": "產線補貨 +2"}, "style": "warn",
                 "effect": {"type": "increment_clamped", "state_key": "stock", "delta": 2, "max": 6, "conduit": "replenish_lane"}},
            ],
            "scenarios": [
                {"id": "flash_sale", "label": {"en": "Flash Sale Surge", "zh": "限時搶購潮"}, "actions": ["fulfill_order", "fulfill_order", "fulfill_order", "fulfill_order", "fulfill_order"]},
                {"id": "restock_cycle", "label": {"en": "Factory Restock", "zh": "工廠補貨週期"}, "actions": ["restock_batch", "restock_batch", "fulfill_order"]},
            ],
            "steps": [
                {"title": {"en": "1. Factory Replenishment", "zh": "1. 產線補貨入庫"}, "caption": {"en": "Finished goods move from the factory valve into the central warehouse.", "zh": "完成品從製造產線送入中央倉儲補充安全庫存。"}, "highlight_parts": ["factory", "warehouse"], "action": "restock_batch"},
                {"title": {"en": "2. On-Time Order Fulfillment", "zh": "2. 準時履約出貨"}, "caption": {"en": "Available inventory clears the green delivery gate straight to customers.", "zh": "現貨庫存通過綠色配送閘門準時送達客戶手中。"}, "highlight_parts": ["warehouse", "delivery_gate"], "action": "fulfill_order"},
                {"title": {"en": "3. Stockout Backorder Protection", "zh": "3. 缺貨待補警示"}, "caption": {"en": "If demand drains the warehouse, excess orders route to the backorder chute.", "zh": "若需求耗盡庫存，超量訂單將進入缺貨待補佇列等待補貨。"}, "highlight_parts": ["warehouse", "backorder_chute"], "action": "fulfill_order"},
            ],
        }

    # Default: rate-limiter (also base for custom)
    return {
        "schema_version": "1.0",
        "id": "token-bucket-valve" if archetype == "rate-limiter" else "custom-isometric-machine",
        "figure": "FIG. 01",
        "title": {"en": title or "Token Bucket Rate Limiter", "zh": "令牌桶限流閥"},
        "subtitle": {"en": "Pressurized brass hopper with drip refill and overflow spill chute", "zh": "具備定速滴注與溢流排放槽的壓力令牌機構"},
        "stage": {"width": 960, "height": 540, "origin_x": 480, "origin_y": 260, "scale": 26},
        "initial_state": {"tokens": 4, "capacity": 6, "accepted": 0, "rejected": 0},
        "metrics": [
            {"key": "tokens", "label": {"en": "Tokens", "zh": "可用令牌"}, "unit": "/6"},
            {"key": "accepted", "label": {"en": "Accepted", "zh": "已放行"}, "unit": ""},
            {"key": "rejected", "label": {"en": "Rejected", "zh": "已限流"}, "unit": ""},
        ],
        "parts": [
            {"id": "drip_feeder", "kind": "feeder", "x": -5.2, "y": -1.4, "z": 1.4, "w": 1.8, "d": 1.8, "h": 1.8, "palette": "cobalt",
             "label": {"en": "Drip Feeder", "zh": "定速滴注器"}, "role": {"en": "Generates fresh tokens at a constant refill rate.", "zh": "以固定速率持續產生新令牌。"}},
            {"id": "hopper", "kind": "hopper", "x": -1.5, "y": -1.5, "z": 0.0, "w": 3.0, "d": 3.0, "h": 3.2, "palette": "brass",
             "label": {"en": "Token Hopper", "zh": "令牌儲槽"}, "role": {"en": "Buffers burst tokens up to max capacity.", "zh": "緩衝突發流量所需令牌直到容量上限。"}, "fill_state_key": "tokens", "fill_max": 6},
            {"id": "output_gate", "kind": "gate", "x": 3.4, "y": -1.2, "z": 0.0, "w": 1.8, "d": 1.8, "h": 1.8, "palette": "teal",
             "label": {"en": "Output Gate", "zh": "放行閘門"}, "role": {"en": "Passes requests downstream when a token is consumed.", "zh": "扣除一枚令牌後放行請求至下游。"}},
            {"id": "spill_chute", "kind": "chute", "x": 2.4, "y": 2.6, "z": 0.0, "w": 2.0, "d": 1.8, "h": 1.4, "palette": "coral",
             "label": {"en": "429 Spill Chute", "zh": "429 溢流槽"}, "role": {"en": "Diverts excess requests with HTTP 429 when bucket is empty.", "zh": "令牌歸零時將超量請求導向 429 限流槽。"}},
        ],
        "conduits": [
            {"id": "refill_pipe", "from_part": "drip_feeder", "to_part": "hopper", "color": "#38bdf8", "label": {"en": "Refill Feed", "zh": "補充管線"}},
            {"id": "output_pipe", "from_part": "hopper", "to_part": "output_gate", "color": "#2dd4bf", "label": {"en": "Allowed Flow", "zh": "放行通道"}},
            {"id": "spill_pipe", "from_part": "hopper", "to_part": "spill_chute", "color": "#fb7185", "label": {"en": "Spill Chute", "zh": "限流排放"}},
        ],
        "triggers": [
            {"id": "send_req", "label": {"en": "Send Request", "zh": "發送請求"}, "style": "primary",
             "effect": {"type": "consume_or_reject", "state_key": "tokens", "cost": 1, "on_ok": "accepted", "on_fail": "rejected", "conduit_ok": "output_pipe", "conduit_fail": "spill_pipe"}},
            {"id": "refill", "label": {"en": "Refill +1", "zh": "補充令牌 +1"}, "style": "warn",
             "effect": {"type": "increment_clamped", "state_key": "tokens", "delta": 1, "max": 6, "conduit": "refill_pipe"}},
        ],
        "scenarios": [
            {"id": "burst_traffic", "label": {"en": "Burst (6 Req)", "zh": "突發流量 (6 次)"}, "actions": ["send_req", "send_req", "send_req", "send_req", "send_req", "send_req"]},
            {"id": "steady_recovery", "label": {"en": "Refill Recovery", "zh": "穩定恢復"}, "actions": ["refill", "refill", "refill", "send_req"]},
        ],
        "steps": [
            {"title": {"en": "1. Constant Token Drip", "zh": "1. 定速補充令牌"}, "caption": {"en": "The drip feeder replenishes the brass hopper up to its 6-token burst ceiling.", "zh": "滴注器以固定速率為儲槽補充令牌，最高達 6 枚突發上限。"}, "highlight_parts": ["drip_feeder", "hopper"], "action": "refill"},
            {"title": {"en": "2. Request Consumes Token", "zh": "2. 請求消耗令牌"}, "caption": {"en": "Each incoming request takes one token and exits cleanly through the teal output gate.", "zh": "每個請求消耗一枚令牌，並從放行閘門順利通過。"}, "highlight_parts": ["hopper", "output_gate"], "action": "send_req"},
            {"title": {"en": "3. Burst Depletion & 429 Spill", "zh": "3. 突發耗盡與 429 限流"}, "caption": {"en": "Once the hopper empties, excess traffic is safely diverted down the red 429 spill chute.", "zh": "當儲槽歸零，超量請求會被導向紅色 429 溢流槽保護系統。"}, "highlight_parts": ["hopper", "spill_chute"], "action": "send_req"},
        ],
    }


def iso_project(stage: dict[str, Any], x: float, y: float, z: float) -> tuple[float, float]:
    sx = stage["origin_x"] + (x - y) * stage["scale"] * COS30
    sy = stage["origin_y"] + (x + y) * stage["scale"] * SIN30 - z * stage["scale"]
    return sx, sy


def label_text(val: Any) -> str:
    if isinstance(val, dict):
        return str(val.get("en") or next(iter(val.values()), ""))
    return str(val or "")


def audit_blueprint(bp: dict[str, Any], html_path: Path | None = None) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    stage = bp.get("stage", {})
    w = float(stage.get("width", 960))
    h = float(stage.get("height", 540))
    margin = 20.0
    parts = bp.get("parts", [])
    part_map: dict[str, dict[str, Any]] = {}

    if not parts:
        errors.append({"code": "NO_PARTS", "message": "Blueprint must define at least one isometric part."})

    # 0. Validate custom_parts definitions and part kinds
    custom_parts = bp.get("custom_parts", {})
    if not isinstance(custom_parts, dict):
        errors.append({"code": "CUSTOM_PART_SCHEMA", "message": "'custom_parts' must be an object mapping kind names to primitive definitions."})
        custom_parts = {}
    for cname, cdef in custom_parts.items():
        if not isinstance(cdef, dict) or not isinstance(cdef.get("primitives"), list) or not cdef["primitives"]:
            errors.append({"code": "CUSTOM_PART_SCHEMA", "message": f"Custom part '{cname}' must define a non-empty 'primitives' list."})
            continue
        for pidx, prim in enumerate(cdef["primitives"]):
            ptype = prim.get("type") if isinstance(prim, dict) else None
            if ptype not in VALID_PRIMITIVES:
                errors.append({
                    "code": "CUSTOM_PART_SCHEMA",
                    "message": f"Custom part '{cname}' primitive[{pidx}] has unsupported type '{ptype}'. Allowed: {sorted(VALID_PRIMITIVES)}.",
                })

    # 1. Duplicate IDs + Kind check + ViewBox clipping + Label bounds
    label_boxes: list[tuple[str, float, float, float, float]] = []
    for p in parts:
        pid = p.get("id", "")
        if not pid:
            errors.append({"code": "MISSING_ID", "message": "Part is missing required 'id'."})
            continue
        pkind = p.get("kind", "box")
        if pkind not in BUILTIN_KINDS and pkind not in custom_parts:
            errors.append({
                "code": "UNKNOWN_PART_KIND",
                "message": f"Part '{pid}' uses kind '{pkind}', which is neither a built-in bespoke kind {sorted(BUILTIN_KINDS)} nor defined in 'custom_parts'.",
            })
        if pid in part_map:
            errors.append({"code": "DUPLICATE_ID", "message": f"Duplicate part id '{pid}'."})
        part_map[pid] = p

        px, py, pz = float(p["x"]), float(p["y"]), float(p["z"])
        pw, pd, ph = float(p["w"]), float(p["d"]), float(p["h"])
        for dx in (0.0, pw):
            for dy in (0.0, pd):
                for dz in (0.0, ph):
                    sx, sy = iso_project(stage, px + dx, py + dy, pz + dz)
                    if sx < margin or sx > w - margin or sy < margin or sy > h - margin:
                        errors.append({
                            "code": "VIEWBOX_CLIP",
                            "message": f"Part '{pid}' corner projects to ({sx:.1f}, {sy:.1f}), outside safe stage [{margin:.0f}..{w-margin:.0f}, {margin:.0f}..{h-margin:.0f}].",
                        })
                        break
                else:
                    continue
                break
            else:
                continue
            break

        lx, ly = iso_project(stage, px + pw * 0.5, py + pd * 0.5, pz + ph + 0.95)
        lbl = label_text(p.get("label"))
        bw = max(88.0, (len(lbl) + 2) * 7.2 + 20.0)
        bx1, by1, bx2, by2 = lx - bw / 2.0, ly - 22.0, lx + bw / 2.0, ly
        if bx1 < 8.0 or bx2 > w - 8.0 or by1 < 8.0 or by2 > h - 8.0:
            errors.append({
                "code": "LABEL_CLIP",
                "message": f"Label badge for '{pid}' projects to [{bx1:.1f}..{bx2:.1f}, {by1:.1f}..{by2:.1f}], clipping outside stage [8..{w-8:.0f}, 8..{h-8:.0f}].",
            })
        label_boxes.append((pid, bx1, by1, bx2, by2))

    # 2. 3D AABB solid collision check
    eps = 0.05
    for i in range(len(parts)):
        a = parts[i]
        if a.get("allow_overlap"):
            continue
        for j in range(i + 1, len(parts)):
            b = parts[j]
            if b.get("allow_overlap"):
                continue
            ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["d"], b["y"] + b["d"]) - max(a["y"], b["y"])
            oz = min(a["z"] + a["h"], b["z"] + b["h"]) - max(a["z"], b["z"])
            if ox > eps and oy > eps and oz > eps:
                errors.append({
                    "code": "GEOM_COLLISION",
                    "message": f"Parts '{a['id']}' and '{b['id']}' intersect in 3D space (overlap={ox:.2f}x{oy:.2f}x{oz:.2f}).",
                })

    # 3. Label bounding-box collision check
    for i in range(len(label_boxes)):
        id1, x1a, y1a, x1b, y1b = label_boxes[i]
        for j in range(i + 1, len(label_boxes)):
            id2, x2a, y2a, x2b, y2b = label_boxes[j]
            if x1a < x2b and x1b > x2a and y1a < y2b and y1b > y2a:
                errors.append({
                    "code": "LABEL_OVERLAP",
                    "message": f"Projected labels for '{id1}' and '{id2}' overlap on screen.",
                })

    # 4. Conduit mount termination check
    conduit_ids: set[str] = set()
    for c in bp.get("conduits", []):
        cid = c.get("id", "<unnamed>")
        conduit_ids.add(cid)
        fp, tp = c.get("from_part"), c.get("to_part")
        if fp not in part_map or tp not in part_map:
            errors.append({
                "code": "CONDUIT_MOUNT",
                "message": f"Conduit '{cid}' references missing part(s): from='{fp}', to='{tp}'.",
            })
        elif fp == tp:
            errors.append({
                "code": "CONDUIT_MOUNT",
                "message": f"Conduit '{cid}' cannot self-loop on '{fp}'.",
            })

    # 5. State, trigger, scenario & step integrity
    init_state = bp.get("initial_state", {})
    trigger_ids: set[str] = set()
    for tr in bp.get("triggers", []):
        tid = tr.get("id", "")
        trigger_ids.add(tid)
        eff = tr.get("effect", {})
        for sk_name in ("state_key", "from_key", "to_key"):
            skey = eff.get(sk_name)
            if skey and skey not in init_state:
                errors.append({"code": "STATE_GRAPH", "message": f"Trigger '{tid}' references unknown state key '{skey}' ({sk_name})."})
        for ck in ("conduit", "conduit_ok", "conduit_fail"):
            if eff.get(ck) and eff[ck] not in conduit_ids:
                errors.append({"code": "STATE_GRAPH", "message": f"Trigger '{tid}' references unknown conduit '{eff[ck]}'."})

    for sc in bp.get("scenarios", []):
        for act in sc.get("actions", []):
            if act not in trigger_ids:
                errors.append({"code": "STATE_GRAPH", "message": f"Scenario '{sc.get('id')}' references unknown trigger '{act}'."})

    for idx, st in enumerate(bp.get("steps", []), start=1):
        for hp in st.get("highlight_parts", []):
            if hp not in part_map:
                errors.append({"code": "STATE_GRAPH", "message": f"Step {idx} highlights unknown part '{hp}'."})
        if st.get("action") and st["action"] not in trigger_ids:
            errors.append({"code": "STATE_GRAPH", "message": f"Step {idx} references unknown trigger '{st['action']}'."})

    # 6. Optional rendered HTML zero-CDN & accessibility check
    if html_path is not None:
        raw = html_path.read_text(encoding="utf-8")
        if re.search(r"<(script|link)[^>]+https?://", raw, re.IGNORECASE):
            errors.append({"code": "HTML_CDN", "message": "Rendered HTML contains external http/https script or stylesheet CDN links."})
        for req_token, desc in [
            ('role="img"', "SVG role='img'"),
            ("aria-label=", "ARIA labels"),
            ("prefers-reduced-motion", "reduced-motion media query"),
            ("addEventListener(\"keydown\"", "keyboard navigation"),
        ]:
            if req_token not in raw:
                errors.append({"code": "HTML_A11Y", "message": f"Rendered HTML is missing {desc}."})

    return {
        "status": "pass" if not errors else "fail",
        "part_count": len(parts),
        "conduit_count": len(bp.get("conduits", [])),
        "trigger_count": len(trigger_ids),
        "errors": errors,
        "warnings": warnings,
    }


def render_html(bp: dict[str, Any], out_path: Path) -> None:
    if not TEMPLATE_PATH.is_file():
        raise FileNotFoundError(f"Template not found: {TEMPLATE_PATH}")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    page_title = html.escape(label_text(bp.get("title")) or "Kinetic System Forge")
    safe_json = json.dumps(bp, ensure_ascii=False).replace("</", "<\\/")
    rendered = template.replace("__PAGE_TITLE__", page_title).replace("__BLUEPRINT_JSON__", safe_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="forge_machine.py",
        description="Scaffold, geometrically audit, and render interactive isometric system machines.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold a starter machine blueprint JSON.")
    p_init.add_argument("blueprint", help="Output path for blueprint JSON.")
    p_init.add_argument(
        "--archetype",
        choices=[
            "rate-limiter", "lru-cache", "message-queue", "circuit-breaker",
            "solar-microgrid", "bio-atp-cycle", "supply-chain", "custom",
        ],
        default="rate-limiter",
        help="Starter cross-domain mechanical metaphor archetype.",
    )
    p_init.add_argument("--title", default=None, help="Optional English title override.")

    p_audit = sub.add_parser("audit", help="Run deterministic 3D geometry, mount, label, state, and HTML/A11Y checks.")
    p_audit.add_argument("blueprint", help="Path to blueprint JSON.")
    p_audit.add_argument("--html", default=None, help="Optional rendered HTML file to audit for zero-CDN and A11Y.")
    p_audit.add_argument("--json", action="store_true", help="Print machine-readable JSON report.")

    p_render = sub.add_parser("render", help="Compile an audited blueprint JSON into a zero-CDN interactive HTML simulator.")
    p_render.add_argument("blueprint", help="Path to blueprint JSON.")
    p_render.add_argument("--output", "-o", required=True, help="Output HTML file path.")
    p_render.add_argument("--skip-audit", action="store_true", help="Skip pre-render geometry audit.")

    args = parser.parse_args(argv)

    if args.cmd == "init":
        bp = build_archetype(args.archetype, args.title)
        out = Path(args.blueprint)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(bp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Initialized {args.archetype} blueprint -> {out}")
        return 0

    bp_path = Path(args.blueprint)
    if not bp_path.is_file():
        print(f"Error: blueprint not found: {bp_path}", file=sys.stderr)
        return 2
    bp = json.loads(bp_path.read_text(encoding="utf-8"))

    if args.cmd == "audit":
        html_p = Path(args.html) if args.html else None
        report = audit_blueprint(bp, html_p)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"Status: {report['status'].upper()} (parts={report['part_count']}, conduits={report['conduit_count']}, triggers={report['trigger_count']})")
            for err in report["errors"]:
                print(f"  [ERROR] ({err['code']}) {err['message']}")
        return 0 if report["status"] == "pass" else 1

    if args.cmd == "render":
        if not args.skip_audit:
            report = audit_blueprint(bp)
            if report["status"] != "pass":
                print("Audit failed; fix blueprint errors before rendering:", file=sys.stderr)
                for err in report["errors"]:
                    print(f"  [ERROR] ({err['code']}) {err['message']}", file=sys.stderr)
                return 1
        out_html = Path(args.output)
        render_html(bp, out_html)
        print(f"Rendered interactive isometric simulator -> {out_html}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
