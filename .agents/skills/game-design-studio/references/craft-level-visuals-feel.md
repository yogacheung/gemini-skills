# Level Design, Game Visuals & Game Feel Craft Reference

Inspired by cross-engine production standards (`gamedev-skills/awesome-gamedev-agent-skills`).

## 1. Level Design (Metrics, Blockout, Gating & Pacing)

1. **Lock Player Metrics First**: Before placing a single platform or corridor, define exact movement metrics in code constants:
   - `PLAYER_WIDTH`, `PLAYER_HEIGHT`, `MAX_JUMP_HEIGHT`, `MAX_JUMP_DIST`, `DASH_DIST`, `DOOR_CLEARANCE (>= 1.5x player)`.
2. **Greybox Blockout Before Art**: Build and playtest geometry with plain labeled blocks until sightlines, flow, and jump arcs feel right.
3. **Key / Ability Gating & Zero Soft-Locks**:
   - Model rooms/gates as a directed reachability graph (`Start -> Key/Ability -> Locked Gate -> Goal`).
   - Verify no one-way drop or consumable gate can trap the player without a reset/escape path.
4. **Pacing & Sightlines**:
   - Alternate intensity beats (`Teach -> Test -> Twist -> Rest`) instead of flat enemy spam.
   - Use leading lines, lighting pools, and landmarks so the player's eye naturally spots the objective without a wall of tutorial text.

---

## 2. Game Visuals (3-Tier Value Separation & Readability)

1. **Three-Tier Value Hierarchy** (prevents visual mud):
   - **Background**: Low contrast (`15–35%`), cooler/desaturated tones.
   - **Midground / Playable Terrain**: Medium contrast (`40–60%`), crisp collision edges.
   - **Foreground Actors, Pickups & Projectiles**: High contrast (`80–100%`), unmistakable silhouette at `1x` zoom.
2. **Palette Lock & Telegraphing**:
   - Lock 4–6 core palette tokens per biome; reserve one bright danger hue strictly for enemy attacks/hazards.
   - Every lethal enemy attack must show a clear **anticipation wind-up** (`180–350ms` flash/pose/reticle) before active hit frames.

---

## 3. Game Feel ("Juice" & Tactile Responsiveness)

1. **Responsive Controls**:
   - **Input Buffering (`80–120ms`)**: Pressing jump/attack slightly before landing or cooldown end executes on the first valid frame.
   - **Coyote Time (`80–110ms`)**: Allow jumping briefly after walking off a ledge.
2. **Impact & Motion Feedback**:
   - **Hit-Stop (`30–90ms`)**: Brief freeze-frame on heavy impacts so hits carry weight.
   - **Trauma-Based Screen Shake**: Store `trauma in [0..1]`, decay smoothly (`trauma = max(0, trauma - decay * dt)`), and apply `shake = maxOffset * trauma * trauma` (respecting a **Reduced Shake** accessibility toggle).
   - **Squash & Stretch + Easing**: Compress on landing (`scaleX=1.18, scaleY=0.84`), stretch on launch, and ease UI/camera motion with spring or cubic curves instead of linear lerps.
   - **Layered Audio**: Pair visual hits with pitch-varied SFX (`±8%` random pitch) so repeated actions never sound robotic.
