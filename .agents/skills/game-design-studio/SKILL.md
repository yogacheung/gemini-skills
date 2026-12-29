---
name: game-design-studio
description: Orchestrates end-to-end game design and phased production planning (genre, world, characters, core loop, art/audio) with a zero-CDN interactive HTML Game Design Bible and live progress tracker. Don't use for engine crash debugging (use systematic-debugging) or SaaS web apps (use enterprise-frontend-architect).
---

# Game Design & Production Studio

Use this skill to design, document, track, and iteratively build a video game from initial concept through playable vertical slice and launch—producing a structured JSON Game Design Bible and a self-contained, interactive HTML dashboard.

## 7-Stage Game Design & Build Process

Consult [references/game-production-blueprint.md](references/game-production-blueprint.md) for genre loops, platform constraints, and UI/UX checklists:

1. **Concept, Genre & Platform Lock**: Define the 1-sentence hook, genre/sub-genre, target platforms (PC, Mobile, Web, Console), engine (Godot, Unity, Unreal, Phaser), and 3 core design pillars.
2. **Story, Lore & World Background**: Establish the premise, setting/history, regions or biomes, factions, and act-by-act narrative beats.
3. **Characters & Progression**: Define protagonists, allies, and antagonists with roles, motivations, abilities, visual silhouettes, and stat/narrative arcs.
4. **Core Loop, Level Design & Systems**: Map the 30-second action loop, session loop, meta-progression loop, player movement metrics, greybox blockouts with ability-gating/soft-lock checks, pacing (`Teach -> Test -> Twist -> Rest`), and balance/economy rules.
5. **Game Visuals, Game Feel ("Juice") & Audio Direction**: Specify 3-tier figure-ground value separation, silhouette readability, attack telegraphing, tactile feel (input buffering, coyote time, hit-stop `30–90ms`, trauma² screen shake with reduced-shake toggle, squash-and-stretch), HUD layout, accessibility, and pitch-varied SFX cues (see [references/craft-level-visuals-feel.md](references/craft-level-visuals-feel.md)).
6. **Phased Build Roadmap**: Break production into `Concept` → `Prototype` → `Vertical Slice` → `Alpha` → `Beta` → `Launch` tasks tagged by discipline (`design`, `code`, `art`, `audio`, `qa`) with owners and priorities.
7. **Interactive HTML Bible & Live Tracker (`scripts/game_studio.py`)**: Keep all game design data and tasks in a single JSON file and render a zero-CDN interactive HTML dashboard to inspect, filter, update, and export reports.

## Deterministic CLI Workflow

```bash
# 1. Initialize a structured Game Design Bible JSON
python3 .agents/skills/game-design-studio/scripts/game_studio.py init /tmp/game_bible.json \
  --title "Starlight Drifters" --genre "Action Roguelite" --platforms PC Web --engine Godot

# 2. Add characters or production tasks, and update task status
python3 .agents/skills/game-design-studio/scripts/game_studio.py add-character /tmp/game_bible.json \
  --name "Kael" --role "Protagonist" --faction "Drifters" --abilities "Phase Dash, Grapple"
python3 .agents/skills/game-design-studio/scripts/game_studio.py add-task /tmp/game_bible.json \
  --phase "Vertical Slice" --discipline code --title "Implement combat state machine" --priority P0
python3 .agents/skills/game-design-studio/scripts/game_studio.py update-task /tmp/game_bible.json \
  --id T-01 --status done --notes "Playtested at 60 FPS"

# 3. Print progress summary and render interactive HTML Bible & Tracker
python3 .agents/skills/game-design-studio/scripts/game_studio.py summary /tmp/game_bible.json
python3 .agents/skills/game-design-studio/scripts/game_studio.py render /tmp/game_bible.json \
  --output /tmp/game_bible.html
```

Run `--help` on `scripts/game_studio.py` for all subcommands and `--json` flags.
