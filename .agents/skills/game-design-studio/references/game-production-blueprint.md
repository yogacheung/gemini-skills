# Game Production Blueprint Reference

Use these reference matrices during Stages 1–6 to make concrete, scope-realistic design decisions.

## 1. Game Types & Core Loop Templates

| Genre / Type | 30-Second Core Loop | Session / Meta Loop | Primary Risk to De-Risk Early |
| :--- | :--- | :--- | :--- |
| **Action / Roguelite** | Move → Dodge → Strike → Collect loot | Run → Upgrade build → Permanent unlock | Game feel, hit-stop, input responsiveness |
| **Narrative RPG / Adventure** | Explore → Converse → Choose → Discover | Quest arc → Character growth → World state | Branching scope explosion & dialogue volume |
| **Strategy / Tactics** | Scout → Position → Execute turn → Adapt | Campaign map → Tech tree → Roster | AI readability & late-game snowballing |
| **Puzzle / Cozy Sim** | Observe → Place/Combine → Clear/Harvest | Unlock tools → Expand hub → Story beats | Difficulty curve & onboarding clarity |
| **Multiplayer / Co-op** | Coordinate → Objective → Clutch → Extract | Matchmaking → Cosmetics/Rank → Seasons | Netcode latency, lobby flow, solo fallback |

## 2. Target Platform Constraints

| Platform | Input & UX Focus | Technical Budget & Constraints |
| :--- | :--- | :--- |
| **PC (Steam / Desktop)** | Keyboard+mouse + full gamepad hot-swap, ultrawide HUD scaling | 60+ FPS baseline, graphics settings menu, cloud saves |
| **Web (HTML5 / WebGL)** | Instant zero-install load, mouse/touch parity, mute toggle | Initial bundle `< 15 MB`, progressive asset streaming, AudioContext unlock |
| **Mobile (iOS / Android)** | One-thumb or dual-thumb safe zones, short 2–5 min sessions | Thermal/battery budget, portrait/landscape notch safe areas, offline resilience |
| **Console (Switch / PS / Xbox)** | Controller-first focus navigation, readable 10-foot UI text (`>= 24px`) | Strict certification (TRC/Lotcheck), fixed frame pacing, suspend/resume |

## 3. UI / UX & Accessibility Checklist

- **First-Time User Experience (FTUE)**: Player performs the core verb within 30 seconds without reading a wall of text.
- **HUD Clarity**: Keep active combat/gameplay HUD to `<= 4` glanceable clusters (health/resource, objective, minimap/compass, action bar).
- **Accessibility Baseline**: Subtitles with speaker labels, colorblind-safe iconography (never rely on red/green alone), remappable inputs, text scale toggle, and screen-shake toggle.
- **Feedback Loops**: Pair every player action with visual, audio, and timing feedback (anticipation, impact, recovery).

## 4. Production Milestone Gates

1. **Concept Gate**: 1-page pitch, 3 pillars, target platform, and scope ceiling approved.
2. **Greybox Prototype**: Core 30-second loop is fun with placeholder shapes (zero final art).
3. **Vertical Slice**: 5–10 minutes of representative gameplay with target art, UI, audio, and performance.
4. **Alpha (Feature Complete)**: All core systems, levels, and story beats playable end-to-end.
5. **Beta (Content & Polish)**: Final art/audio integrated, accessibility verified, zero P0/P1 bugs.
6. **Launch & Post-Launch**: Storefront builds verified, telemetry/crash reporting active, patch cadence ready.
