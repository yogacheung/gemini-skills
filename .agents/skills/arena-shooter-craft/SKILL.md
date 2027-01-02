---
name: arena-shooter-craft
description: Designs and polishes top-down 2D arena action-shooter mechanics—twin-stick movement/aiming, dash i-frames, wave/boss AI, roguelite upgrades, per-character Special Skill charge/recharge loops, keycap HUD docks, and layered Canvas VFX/SFX—while keeping visual style and characters driven by the user. Don't use for non-shooter genres or general web-game workflow/testing alone (pair with web-game-workflow).
---

# Top-Down Arena Shooter Craft

Provides battle-tested combat systems, wave/boss AI, Special Skill charge/recharge loops, and artisan Canvas VFX/SFX for top-down 2D arena shooters without hardcoding theme, visual style, or characters.

## Workflow

1. **Lock Theme, Style & Roster From User**:
   - Confirm the user's chosen art style, theme, playable characters, and enemy/boss roster before writing domain data.
   - Pair with `web-game-workflow` for local asset caching, input hygiene, and Playwright verification.

2. **Build Responsive Core Combat Loop (Desktop & Mobile Parity)**:
   - **Desktop/Web**: Implement `WASD`/Arrow movement, mouse-aimed firing with a custom crosshair, `F` Auto-Fire toggle, and `Space`/`Shift` Dash with invulnerability frames and motion afterimages.
   - **Mobile/Touch (iOS/Android)**: Implement a floating translucent touch virtual joystick (touch-and-drag anywhere in the play area), smart auto-aim & auto-fire targeting the nearest enemy, safe-area HUD padding, and bottom-right thumb buttons for **DASH** and **SPECIAL SKILL** with haptic feedback.
   - Add crisp combat feedback: floating damage numbers (with distinct labels/colors for critical, effective, or resisted hits), combo multiplier, hit-stop micro-freezes on heavy kills, and toggleable screen shake.

3. **Build Wave Director, Multi-Boss Escalation & Dynamic Cover**:
   - Mix distinct enemy AI archetypes (rushers, strafing ranged shooters, telegraphed chargers, teleporters) with pairwise soft separation so swarms stay visually readable.
   - Schedule rarity-tiered random milestone Boss waves (deduplicating bosses within a run) with a dedicated HUD Boss HP bar, entrance audio cue, and varied attack patterns (radial rings, aimed spreads, charges/teleports). For late-game gauntlets, escalate to simultaneous **Multi-Boss waves** (dual-boss and triple-boss finales) by spreading boss spawn X positions across the arena (`0.24–0.76` width) and handing off the active Boss HP bar and boss BGM to the next living boss until all bosses fall.
   - Start waves open (no static clutter at spawn), then introduce destructible/timed cover barriers dynamically via a telegraphed arena event (delivering 1 barrier at a time and reallocating after destruction), plus between-wave 3-card upgrade drafts and optional Endless/Ultimate modes.

4. **Implement Character Special Skills, Context-Aware Pickups & Transformations**:
   - Give each playable character a **mechanically distinct Special Skill** (e.g., targeted multi-strike + slow/stun, persistent floor hazard zones, sweeping beam + shield, gravity vortex + detonation) rather than reusing one generic burst.
   - Gate casting below `100%`, reset charge to `0%` on cast, and mark skill-dealt damage (`fromSkill = true`) so skills never self-refill their own meter.
   - Bind **`Q`**, **`R`**, **`E`**, and **`Right-Click`** plus a clickable **HUD Skill Keycap Dock** (`[Q / R]`) showing skill name, charge %, and pulsing `READY!` state.
   - Make special pickups **context-aware**: cap boss ally/summon drops to `dropRarity <= bossRarity`, disable summon drops in hardcore/ultimate challenge modes, and when the active character cannot use a transformation stone (ineligible or already transformed), **do not magnet-pull or consume it**—leave it calmly on the ground with a subtle `SWITCH` cue so the player can tag in an eligible teammate.

5. **Polish Artisan Canvas VFX, Multi-Phase Transformations & Per-Skill SFX**:
   - Follow [references/shooter-vfx-and-systems.md](references/shooter-vfx-and-systems.md) to render layered Ready Auras (breathing radial glow, counter-rotating tapered crescent arcs with spark tips, orbiting motes—never crude `setLineDash` circles), 3-phase transformation animations (Resonance → Cocoon/God-Rays → Perimeter Shatter Burst keeping the revealed sprite unobstructed), expanding shockwaves, screen-edge vignette flashes, and steady-clock procedural Web Audio SFX/BGM.

## References

- Artisan Ready Aura, per-character Special Skill VFX archetypes, and procedural SFX recipes: [references/shooter-vfx-and-systems.md](references/shooter-vfx-and-systems.md)

## Guardrails

- Never hardcode specific franchises, character names, or art palettes unless requested by the user.
- Keep friendly projectiles, enemy projectiles, and arena backgrounds clearly separated in contrast and silhouette so late-wave bullet patterns remain readable.
