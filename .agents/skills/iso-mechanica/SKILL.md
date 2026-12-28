---
name: iso-mechanica
description: Transforms concepts from any field—software, cloud, hardware/robotics, physics/energy, biology/medicine, finance, supply chain, and STEM education—into interactive, mechanically plausible isometric SVG machines and interactive Exploded View assembly diagrams with four-tone shading, live simulation controls, bilingual EN/ZH educator overlays, and deterministic 3D geometry/mount/accessibility auditing. Don't use for mind maps, flashcards, or cheat sheets (use study-visual-forge), Python Manim video renders (use manim-explainer), React Remotion videos (use remotion-video-studio), or static Mermaid flowcharts.
---

# Iso Mechanica

Build interactive, tactile **isometric mechanical machines** that physically embody how any system works—turning concepts across **software, physics/energy, biology/medicine, robotics/hardware, finance, supply chain, and education** into living, inspectable instruments instead of flat boxes-and-arrows diagrams.

## When to Use
- Explaining any dynamic process or system visually: software architectures, energy microgrids, biological cycles (ATP, circulation, synapses), supply chains, financial liquidity, robotics pipelines, or STEM lessons.
- Creating embeddable, offline-ready interactive teaching tools, technical RFC visualizers, or stakeholder architecture demos.
- Auditing isometric machine geometry so parts never clip, pipes always terminate on real mounts, and labels never collide.

## When Not to Use
- Rendered MP4/WebM math videos -> use `manim-explainer` or `remotion-video-studio`.
- Static text-only diagrams or quick architecture sketches -> use standard Mermaid blocks.
- Full SaaS web applications -> use `enterprise-frontend-architect` or `craft-web-design`.

## Workflow

### Step 1: Research Domain & Fetch Project-Specific Part References
Before scaffolding, inspect the user's project (codebase, architecture docs, or web search for domain-accurate physical mechanisms) to identify:
1. Which **default bespoke parts** already fit the system (`hopper`, `feeder`, `valve`, `gate`, `chute`, `box`).
2. Which **project-specific bespoke parts** should be researched and synthesized for clearer presentation (e.g., a LiDAR turret for a robotics project, stacked disk platters for a database engine, a gantry crane for a garbage collector, or a heat-sink coil for a circuit breaker).

Scaffold a starting blueprint with `scripts/forge_machine.py`:
```bash
python3 scripts/forge_machine.py init blueprint.json --archetype solar-microgrid --title "Solar Microgrid"
```
Available cross-domain archetypes:
- **Software & Cloud**: `rate-limiter`, `lru-cache`, `message-queue`, `circuit-breaker`
- **Energy & Physics**: `solar-microgrid`
- **Biology & Life Sciences**: `bio-atp-cycle`
- **Business & Logistics**: `supply-chain`
- **Blank / Any Field**: `custom`

### Step 2: Compose Default & Custom Bespoke Parts, Conduits, States & Scenarios
Edit `blueprint.json` so every component looks unmistakably like its real-world role (see [metaphors-and-geometry.md](references/metaphors-and-geometry.md) for the default visual kit, `custom_parts` 3D primitive composer, projection math, and JSON schema):
- **Default bespoke `parts`**: Use specific built-in kinds (`hopper`, `feeder`, `valve`, `gate`, `chute`) rather than plain `box`:
  - `hopper`: translucent sight-glass tank with live stacked token discs, graduated ticks, and embedded count readout.
  - `feeder`: pressurized cylinder with top gauge dial, support legs, brass nozzle, and animated droplet.
  - `valve`: manifold with spoked handwheel on top and directional front inlet arrow.
  - `gate`: arched pass-through portal with green checkmark and top status beacon.
  - `chute`: open-top reject bin with yellow/black hazard stripes and `✕` emblem.
- **Project-specific `custom_parts`**: For any field or domain, define reusable custom kinds inside `"custom_parts"` using 11 safe, declarative 3D primitives (`prism`, `cylinder`, `disc_stack`, `dial`, `beacon`, `arrow`, `hazard_band`, `dome`, `fin_array`, `ring`, `bar_meter`) and 12 domain palettes (`brass`, `steel`, `cobalt`, `teal`, `coral`, `amber`, `slate`, `emerald`, `violet`, `copper`, `ivory`, `crimson`) with live `state_key` bindings and custom badge `icon`.
- **`conduits`**: 3D cased pipes with animated flow cores and midpoint directional arrowheads connecting declared `from_part` and `to_part` mounts (never floating in space).
- **`states` & `triggers`**: Live model variables, user-clickable trigger buttons (`consume_or_reject`, `increment_clamped`, `transfer` conservation flow, `set_state`), scenario presets, and animated responses.
- **`steps`**: Ordered step-by-step walkthrough frames for Play/Pause and Step Forward/Back narration.

### Step 3: Run the Deterministic Engineering Audit
Always run the geometry and integrity auditor before rendering:
```bash
python3 scripts/forge_machine.py audit blueprint.json --json
```
The auditor exits non-zero if any check fails:
1. **3D Solid Intersection Check** — flags unintended overlapping solids.
2. **Conduit Mount Termination Check** — verifies every pipe starts and ends on valid component bounds.
3. **Isometric ViewBox & Label Clipping Check (`VIEWBOX_CLIP`, `LABEL_CLIP`)** — projects all 8 corners of every 3D part *and* every floating callout badge into 2D SVG coordinates and ensures clean margins.
4. **Callout Label Overlap Check** — detects colliding label bounding boxes.
5. **State & Trigger Integrity Check** — verifies all triggers, scenario presets, and walkthrough steps reference valid parts and state keys.

Fix every reported error in `blueprint.json` and re-run `audit` until `"status": "pass"`.

### Step 4: Render & Audit the Interactive Simulator
Compile the audited blueprint into a self-contained, zero-CDN interactive simulator:
```bash
python3 scripts/forge_machine.py render blueprint.json --output machine_simulator.html
python3 scripts/forge_machine.py audit blueprint.json --html machine_simulator.html --json
```
The rendered simulator includes:
- **True Isometric SVG Stage** with painter's depth sorting, four-tone directional shading, animated flow pulses, and clickable component inspection.
- **Simulation Transport**: Play / Pause, Step Back / Forward, Reset, Speed slider (`0.5x`–`2.5x`), and Scenario Presets.
- **Live Trigger Deck & Telemetry HUD**: Inject live events (e.g., burst requests, cache lookups, fault trips) and watch physical gauges, carriages, state variables, and the timestamped event trace update in lockstep.
- **Interactive Exploded View (`E` shortcut + `0%–100%` slider)**: Smoothly separates components radially and vertically (or along custom `explode_offset: [ox, oy, oz]`) with dashed isometric assembly guide rails and numbered part tags (`#01`, `#02`, ...) so learners can inspect internal structure and reassemble on demand.
- **Educator Addons**: Instant `EN / 繁中` bilingual toggle, Dark/Light studio blueprint theme switch, keyboard shortcuts (`Space`, `←`, `→`, `E`, `R`, `L`), `prefers-reduced-motion` support, and one-click **Export SVG** + **Export JSON**.

## Verification Gate
Before finishing any machine build:
1. `python3 scripts/forge_machine.py audit <blueprint.json> --html <output.html> --json` returns exit code `0` with zero errors.
2. Open the rendered HTML in a browser (or verify with `playwright-local-verify`) to confirm clean layout, interactive triggers, and zero console errors.
