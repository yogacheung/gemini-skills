# Arena Shooter VFX, Special Skills & Systems Reference

Reusable Canvas 2D visual effects, Special Skill loop rules, and Web Audio recipes for top-down arena action shooters.

## 1. Special Skill Charge / Recharge Rules

- **Accumulation**: Award charge on normal hits, enemy defeats, pickups, and a gentle passive combat trickle so players never stall while kiting.
- **Strict Recharge**: Pass `fromSkill = true` when applying Special Skill damage and skip charge gain on those hits so casting resets charge to `0%` and requires normal combat to recharge.
- **Dual Readiness Signaling**:
  1. **HUD Skill Keycap Dock**: Dedicated bottom-corner button showing `[Q / R]`, skill icon/name, fill bar, and a glowing `READY!` pulse at `100%` (blur focus on click).
  2. **On-Canvas Ready Aura**: Drawn *behind* the character sprite so players see readiness without glancing away from bullets.

## 2. Artisan Ready Aura (No Crude Dashed Circles)

Replace plain `ctx.setLineDash(...)` rings on player auras and hazard zones with four layered primitives:

1. **Breathing Radial Glow**: Soft radial gradient in the character's accent color (`0% -> 26% -> 48% -> 0%` alpha) pulsing smoothly with `Math.sin(elapsed * 5.5)`.
2. **Thin Inner Harmonic Ring**: Subtle `1.25px` low-alpha ring for visual framing.
3. **Counter-Rotating Tapered Energy Arcs**: Two `lineCap = 'round'` crescent arcs (`~0.52 * Math.PI`) in the accent color, overlaid with a brighter highlight stroke along the leading half and a small white spark dot at each arc head.
4. **Orbiting Energy Motes**: Three small counter-rotating orbs (`accent` outer + pale core) slightly outside the crescent ring.

## 3. Distinct Special Skill VFX Archetypes

- **Targeted Multi-Strike**: Staggered sky-to-ground forked lightning/energy bolts (outer glow + bright core + side branches + impact orb + ground shockwave) applying brief slow/stun with crackling sparks on affected enemies.
- **Persistent Floor Hazard Zones**: Pulsing radial magma/acid/frost pools with smooth rotating rim arcs, rising ember/mist particles, and periodic DoT ticks.
- **Sweeping Beam + Protective Barrier**: Translucent bubble shield around the caster plus rotating or cursor-tracked multi-layer beams (outer aura, mid energy wave, bright white core, animated flow dashes or muzzle charge orb) that erase enemy projectiles on contact.
- **Gravity Vortex & Collapse Detonation**: Dark event-horizon core, 3 rotating spiral accretion arms, inward pull on non-boss foes, periodic drain ticks, and a large expanding shockwave ring on collapse.

## 4. Cast Feedback & Web Audio Procedural SFX

- **Activation Shockwave**: Expanding ring from caster position fading in alpha and stroke width.
- **Screen-Edge Vignette Flash**: Brief radial edge glow tinted to the skill's accent color (`alpha` decaying over `~0.35s`).
- **Per-Skill Procedural SFX & Haptics**: Unlock audio safely on first gesture, synthesize distinct frequency sweeps and waveforms per skill archetype (crackle/clap, low roar, pressurized surge, harmonic laser hum, eerie reverse swell), and wire a global mute toggle. On mobile (iOS/Android), pair dash, super-effective hits, skill casts, wave clears, and damage taken with native haptic pulses (`UIImpactFeedbackGenerator` / `UINotificationFeedbackGenerator`) plus a Haptics toggle in Settings.

## 5. Mobile / Portrait & Landscape Touch Ergonomics

- **Viewport Zoom-Out (`worldScale`)**: On narrow phones, scale the arena camera slightly outward so players keep adequate bullet-dodge reaction distance in both portrait and landscape orientations.
- **Floating Virtual Joystick**: Spawn a translucent joystick base + thumb knob at `touchesBegan` so the player's thumb never misses a fixed corner control; clamp vector magnitude cleanly and reset on `touchesEnded` / `touchesCancelled` / pause.
- **Smart Auto-Aim & Auto-Fire**: Automatically track and fire at the closest active enemy while the player focuses on dodging, positioning, and timing Dash/Skill bursts.
- **Thumb Action Cluster**: Place circular **DASH** (cooldown sweep ring) and larger **SPECIAL SKILL** (radial charge progress ring + pulsing glow at `100%`) buttons in the bottom-right safe zone, keeping the top HUD ultra-slim, translucent, and clear of notches/Dynamic Island across orientation rotations.

## 6. Multi-Phase Transformations, Context-Aware Pickups & Multi-Boss Handoff

- **3-Phase Transformation Sequence** (in-arena with `~0.16x` cinematic slow-motion, or in-menu 60 FPS Canvas showcase):
  1. **Resonance (`0–45%`)**: Subtle radial spotlight, rotating prismatic seal ring, and 18–24 energy orbs spiraling inward as the base sprite pulses.
  2. **Cocoon & Morph (`45–75%`)**: 8–10 rotating radiant god-rays, luminous energy cocoon with criss-crossing ribbon arcs, and silhouette brightness flash (`ctx.filter = 'brightness(...)'`) morphing base sprite → transformed sprite.
  3. **Perimeter Shatter Reveal (`75–100%`)**: Start shattering crystal shards on the cocoon perimeter (`dist = shellRadius + speed * t`), never at `dist = 0`, so the newly revealed character stays crisp and unobstructed in the center alongside triple shockwaves, screen shake, and fanfare audio.
- **Context-Aware Pickups**: Before magnetizing or consuming a character-specific pickup (e.g., transformation stone), verify the **active** character is eligible. If not, skip magnet pull and consumption so the pickup remains calmly on the arena floor with a subtle `SWITCH` cue until the player swaps characters.
- **Multi-Boss Handoff & Rarity-Capped Drops**: Spread simultaneous bosses across `0.24–0.76` arena width, transfer `activeBoss` to the next living boss upon defeat (keeping boss HUD/BGM active until all fall), and cap boss-dropped ally/summon pickups to `dropRarity <= bossRarity` (disabling summon drops in hardcore/ultimate challenge modes).
