# Isometric Metaphors, Geometry & Audit Reference

## 1. Cross-Domain Physical Metaphor Catalog

Choose a tangible mechanism whose physical laws directly match the target field's invariants:

| Field | Concept | Physical Machine Metaphor | Recommended Parts & Palettes |
|---|---|---|---|
| **Software & Cloud** | Rate Limiter / LRU Cache / API-DB | Token Hopper + Relief Valve, Sliding Carousel, Rack + Disk Platters | `hopper`, `feeder`, `valve`, `gate`, `chute`, `disc_stack`, `dial` (`cobalt`, `steel`, `brass`) |
| **Energy & Physics** | Solar Microgrid / Heat Engine / Battery | Photovoltaic Fin Array → MPPT Dial Inverter → Bar-Meter Battery → Grid Gate | `fin_array`, `dial`, `bar_meter`, `ring`, `gate` (`cobalt`, `emerald`, `copper`, `amber`) |
| **Biology & Medicine** | ATP Cycle / Circulatory Pump / Neural Synapse | Membrane Feeder → Mitochondrial Synthesis Dome → ATP Hopper → Work Gate | `feeder`, `dome`, `ring`, `hopper`, `gate` (`emerald`, `violet`, `crimson`, `ivory`) |
| **Supply Chain & Ops** | Factory-to-Customer / Cold Chain / Fulfillment | Factory Valve → Central Warehouse Hopper → Delivery Gate + Backorder Chute | `valve`, `hopper`, `gate`, `chute`, `bar_meter` (`copper`, `brass`, `emerald`, `crimson`) |
| **Finance & Economics** | Liquidity Pool / Clearing House / Risk Engine | Deposit Intake → Reserve Vault (`disc_stack`) → Settlement Gate + Margin Call Chute | `valve`, `disc_stack`, `dial`, `gate`, `chute` (`brass`, `emerald`, `slate`, `crimson`) |
| **Robotics & AI** | Sense-Plan-Act / LLM Inference Pipeline | LiDAR Dome → Compute Fin Array → Action Actuator + Safety E-Stop Chute | `dome`, `fin_array`, `dial`, `beacon`, `chute` (`violet`, `cobalt`, `teal`, `coral`) |

---

## 2. Mechanical Part `kind` Visual Reference

Avoid rendering every component as a plain `box`. Choose the `kind` that visually communicates the mechanism's role at a glance:

| `kind` | Rendered Isometric Mechanism | Best Used For |
|---|---|---|
| `hopper` | Translucent sight-glass chamber, brass corner struts, live stacked cylindrical token discs, tick marks, and front `val/max` readout | Token buckets, queue buffers, LRU carousels, thermal coils, storage pools |
| `feeder` | Pressurized vertical cylinder on support legs, top pressure-gauge dial, brass nozzle, animated falling droplet | Rate-limit refillers, clock/heartbeat generators, event emitters |
| `valve` | Bolted manifold with spoked amber handwheel on top and directional front inlet arrow (`→`) | API gateways, client intakes, lookup routers, producer gates |
| `gate` | Arched pass-through portal with glowing green checkmark (`✓`) and top status beacon dome | 200 OK outputs, worker consumers, commit gates, healthy fallbacks |
| `chute` | Open-top reject bin with yellow/black hazard stripes and side `✕` emblem | HTTP 429 spill chutes, LRU eviction chutes, dead-letter queues (DLQ) |
| `box` | Machined enclosure with top status pin (fallback) | Auxiliary static modules or custom structural plinths |

### Project-Specific Bespoke Parts (`custom_parts`)
When a user's project involves domain-specific hardware or concepts (e.g., a LiDAR sensor turret, database disk stack, neural inference core, or solar inverter), research its real-world physical form and define a reusable bespoke kind under `"custom_parts"` in `blueprint.json`. Each primitive uses normalized `[0..1]` local coordinates `(u, v, k)` and sizes `(du, dv, dk)` relative to the part's `(x, y, z, w, d, h)` bounding box:

- **Supported 3D Primitives (11)**: `prism`, `cylinder`, `disc_stack` (live `state_key` + `max`), `dial` (live `state_key` + `max`), `beacon` (`color`), `arrow`, `hazard_band`, `dome` (bioreactors/radars/nuclei), `fin_array` (solar panels/heat sinks/GPU blades, `count`), `ring` (coils/seals/vessels), `bar_meter` (live front-face level gauge, `state_key` + `max`).
- **Supported Palettes (12)**: `brass`, `steel`, `cobalt`, `teal`, `coral`, `amber`, `slate`, `emerald`, `violet`, `copper`, `ivory`, `crimson`.
- **Supported Trigger Effects (4)**: `consume_or_reject`, `increment_clamped`, `transfer` (`from_key` → `to_key`, `amount`, `to_max`, `conduit_ok`, `conduit_fail`), `set_state`.

```json
"custom_parts": {
  "storage_platter": {
    "icon": "💿",
    "primitives": [
      { "type": "prism", "u": 0.0, "v": 0.0, "k": 0.0, "du": 1.0, "dv": 1.0, "dk": 0.22, "palette": "slate" },
      { "type": "disc_stack", "u": 0.08, "v": 0.08, "k": 0.24, "du": 0.84, "dv": 0.84, "dk": 0.62, "palette": "cobalt", "state_key": "shards", "max": 4 },
      { "type": "beacon", "u": 0.35, "v": 0.35, "k": 0.92, "du": 0.3, "dv": 0.3, "dk": 0.08, "color": "#22c55e" }
    ]
  }
}
```
Then assign `"kind": "storage_platter"` to any entry in `"parts"`. `forge_machine.py audit` validates every custom part's primitive types and bindings (`CUSTOM_PART_SCHEMA`, `UNKNOWN_PART_KIND`).

---

## 3. Isometric Projection & Painter's Order

All coordinates live in right-handed 3D world space `(x, y, z)` where `x` goes down-right, `y` goes down-left, and `z` goes straight up.

- **Projection (`30°` orthographic)**:
  - `cos30 = 0.8660254`, `sin30 = 0.5`
  - `screenX = originX + (x - y) * scale * cos30`
  - `screenY = originY + (x + y) * scale * sin30 - z * scale`
- **Painter's Depth Key** (back-to-front draw order):
  - `depth = (x + w * 0.5) + (y + d * 0.5) + (z + h * 0.5) * 0.01`
  - Sort parts ascending by `depth` so rear parts render behind front parts.
- **Four-Tone Shading**:
  - `top`: Brightest highlight (`+18%` luminance)
  - `left`: Mid-light face (`0%` base)
  - `right`: Shaded face (`-18%` luminance)
  - `stroke`: Crisp technical ink line (`1.2px`, dark slate or drafting navy)

---

## 4. Blueprint JSON Schema

```json
{
  "schema_version": "1.0",
  "id": "token-bucket-valve",
  "figure": "FIG. 01",
  "title": { "en": "Token Bucket Rate Limiter", "zh": "令牌桶限流閥" },
  "subtitle": { "en": "Pressurized flow control with burst capacity & spill chute", "zh": "具備突發容量與溢流槽的壓力控流機構" },
  "stage": { "width": 960, "height": 540, "origin_x": 480, "origin_y": 210, "scale": 28 },
  "initial_state": { "tokens": 4, "capacity": 6, "accepted": 0, "rejected": 0, "pressure": 67 },
  "metrics": [
    { "key": "tokens", "label": { "en": "Tokens", "zh": "可用令牌" }, "unit": "/6" },
    { "key": "accepted", "label": { "en": "Accepted", "zh": "已放行" }, "unit": "" },
    { "key": "rejected", "label": { "en": "Rejected", "zh": "已限流" }, "unit": "" }
  ],
  "parts": [
    {
      "id": "hopper",
      "kind": "hopper",
      "x": -1.5, "y": -1.5, "z": 1.0,
      "w": 3.0, "d": 3.0, "h": 3.2,
      "palette": "brass",
      "label": { "en": "Token Hopper", "zh": "令牌儲槽" },
      "role": { "en": "Stores burst tokens up to max capacity.", "zh": "儲存突發流量所需的令牌直到上限。" },
      "fill_state_key": "tokens",
      "fill_max": 6
    }
  ],
  "conduits": [
    {
      "id": "intake_pipe",
      "from_part": "drip_feeder",
      "to_part": "hopper",
      "color": "#38bdf8",
      "label": { "en": "Refill Feed", "zh": "令牌補充管" }
    }
  ],
  "triggers": [
    {
      "id": "send_req",
      "label": { "en": "Send Request", "zh": "發送請求" },
      "style": "primary",
      "effect": { "type": "consume_or_reject", "state_key": "tokens", "cost": 1, "on_ok": "accepted", "on_fail": "rejected", "conduit_ok": "output_pipe", "conduit_fail": "spill_chute" }
    }
  ],
  "scenarios": [
    {
      "id": "burst",
      "label": { "en": "Burst Traffic", "zh": "突發流量" },
      "actions": ["send_req", "send_req", "send_req", "send_req", "send_req"]
    }
  ],
  "steps": [
    {
      "title": { "en": "1. Steady Refill", "zh": "1. 穩定補充" },
      "caption": { "en": "The drip feeder replenishes tokens at a fixed rate until the hopper reaches capacity.", "zh": "滴注器以固定速率補充令牌，直到儲槽達到容量上限。" },
      "highlight_parts": ["drip_feeder", "hopper"],
      "action": "refill"
    }
  ]
}
```

---

## 5. Deterministic Audit Rules

`scripts/forge_machine.py audit` enforces seven strict engineering gates:

1. **No Solid Intersections (`GEOM_COLLISION`)**: Two parts may touch face-to-face (`gap == 0`, e.g., a hopper sitting on a plinth), but their 3D AABBs must not have positive volume overlap (`overlapX > 0.05 and overlapY > 0.05 and overlapZ > 0.05`) unless explicitly marked `"allow_overlap": true` (e.g., an internal moving piston inside a sleeve).
2. **Valid Conduit Terminations (`CONDUIT_MOUNT`)**: Every conduit's `from_part` and `to_part` must match an existing part `id` and cannot self-loop (`from_part != to_part`).
3. **Zero ViewBox Clipping (`VIEWBOX_CLIP`)**: All 8 projected corners of every part must lie inside `[margin, width - margin] x [margin, height - margin]` (default margin `20px`).
4. **Zero Label Clipping (`LABEL_CLIP`)**: Every floating callout badge (including icon prefix and leader-stem offset) must remain strictly inside `[8..width-8, 8..height-8]` so top/side labels never clip.
5. **No Label Collisions (`LABEL_OVERLAP`)**: Projected label badges are checked for 2D bounding-box overlap so text never stacks unreadably.
6. **State & Trigger Integrity (`STATE_GRAPH`)**: Every trigger's referenced state keys and conduits, every scenario's action IDs, and every walkthrough step's `highlight_parts` and `action` must exist.
7. **Zero-CDN & Accessibility (`HTML_A11Y_CDN`)** (when `--html` is passed):
   - Zero `http://` or `https://` script/stylesheet CDN tags.
   - Contains `role="img"`, `aria-label`, keyboard shortcut handler, and `prefers-reduced-motion` media query.
