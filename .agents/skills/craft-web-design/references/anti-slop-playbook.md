# Anti-AI-Slop Web Design Playbook

## 1. Recognized "AI Slop" Tells to Eliminate
- **Typography**: Defaulting to `Inter` / `Roboto` / unstyled `sans-serif` for every heading and body block; uniform `text-lg` prose without measure limits.
- **Layout**: Centered hero title + centered subtitle + 2 centered pills + 3 identical `rounded-2xl` cards with identical padding and icon badges.
- **Color & Surface**: Generic `#ffffff` with purple-indigo-pink linear gradients, or `#0f172a` with identical `bg-slate-900/60 border-slate-800` boxes everywhere.
- **Copy & Micro-UI**: Generic filler badges ("Next-Gen", "Powered by AI") instead of domain-specific telemetry, real pricing, or concrete schedules.

## 2. High-Craft Typography Pairings (`next/font/google`)
| Aesthetic | Display Font | Body Font | Mono / Data Font |
| :--- | :--- | :--- | :--- |
| **Precision Hardware / STEM Lab** | `Space_Grotesk` | `Plus_Jakarta_Sans` | `JetBrains_Mono` |
| **Editorial / Academy** | `Fraunces` | `Plus_Jakarta_Sans` | `JetBrains_Mono` |
| **Modernist / Architectural** | `Syne` | `DM_Sans` | `IBM_Plex_Mono` |

## 3. Layout & Rhythm Patterns
1. **Asymmetric Split Hero**: Anchor headline + primary CTA on the left (7 cols) and a framed visual/telemetry artifact on the right (5 cols), with an explicit status strip or spec bar along the bottom edge.
2. **Hairline Architectural Grid**: Use `border-t border-l` / `divide-y` / `divide-x` grids with sharp or subtle radii (`rounded-lg` / `rounded-xl`) instead of floating detached bubbles.
3. **Varied-Density Bento**: Pair a wide primary card (`md:col-span-2`) with compact secondary cards or a structured spec table so every section has a clear focal hierarchy.
4. **Tactile Interactive States**: Crisp border-color transitions, subtle surface shifts, and visible `focus-visible:ring-2` rings on every interactive control.
