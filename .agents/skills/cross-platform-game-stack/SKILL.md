---
name: cross-platform-game-stack
description: Recommends and scaffolds game engines, frameworks, and idiomatic architectures across Web, Mobile (iOS/Android), Windows, macOS, and Python (Godot 4, Unity, Unreal, SpriteKit, Phaser, PixiJS, Three.js, Flutter Flame, Pygame-CE, Arcade, Ursina) without hardcoding genre, art style, or characters. Don't use for HTML5 Canvas-only build hygiene (use web-game-workflow) or top-down shooter VFX/combat design (use arena-shooter-craft).
---

# Cross-Platform Game Stack & Engine Router

Selects the optimal game engine or framework for any target platform (**Web**, **Mobile**, **Windows**, **macOS**, **Python**) and enforces engine-native architecture, build, and test discipline without assuming genre, visual style, or characters.

## Workflow

1. **Lock Platform, Dimension & Constraints From User**:
   - Confirm target platform(s) (`web`, `mobile`, `windows`, `mac`, `python`), dimension (`2d` or `3d`), preferred language, and distribution target (browser URL, App Store/Play Store, Steam/desktop binary, or local script).
   - Never assume genre, visual style, or character roster—keep those strictly user-driven.

2. **Route to the Right Engine / Framework**:
   - Run the bundled deterministic recommender from this skill's directory to shortlist primary and fallback stacks:
     ```bash
     python3 scripts/recommend_stack.py --platform python --dimension 2d --json
     ```
   - Consult [references/platform-engine-matrix.md](references/platform-engine-matrix.md) when balancing multi-platform export needs (e.g., Web + Mobile + Desktop from one codebase).

3. **Apply Engine-Native Architecture & Guardrails**:
   - Load the matching playbook from [references/engine-playbooks.md](references/engine-playbooks.md) before writing code so project structure, scene lifecycles, physics loops, and packaging follow idiomatic patterns (e.g., Godot "Signal Up, Call Down", Phaser Scene preload/create/update, Pygame-CE fixed-dt `Clock` + `pygbag` web export, Flutter Flame Component System, Unity ScriptableObjects + object pooling).
   - Pair with complementary skills when relevant:
     - `game-design-studio` for 7-stage Game Design Bible & phased task tracking.
     - `web-game-workflow` for HTML5/Canvas/Phaser/PixiJS input hygiene and Playwright verification.
     - `arena-shooter-craft` for top-down 2D shooter combat, Special Skill loops, and layered Canvas VFX.

4. **Verify Build & Headless Smoke Tests**:
   - Run the engine's native headless check or syntax/test runner (see [references/engine-playbooks.md](references/engine-playbooks.md)) and report exact exit codes before finishing.

## References & Scripts

- Platform-by-platform engine & framework matrix (Web, Mobile, Windows, macOS, Python): [references/platform-engine-matrix.md](references/platform-engine-matrix.md)
- Idiomatic architecture, anti-patterns, and CLI verification commands per engine: [references/engine-playbooks.md](references/engine-playbooks.md)
- Deterministic stack recommender CLI (`--help`, `--json`): `scripts/recommend_stack.py`

## Guardrails

- Prefer zero-royalty or lightweight frameworks when the user asks for rapid prototypes, local scripts, or instant browser builds; only recommend heavy editors (Unity/Unreal) when their 3D pipeline, console export, or mobile SDK ecosystem is genuinely needed.
- Never install external third-party skills or engines without user confirmation.
