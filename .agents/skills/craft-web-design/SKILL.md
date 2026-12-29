---
name: craft-web-design
description: Guides bespoke, non-AI-generated web UI/UX design with intentional typography pairings, asymmetric editorial or precision-grid layouts, tactile depth, and deterministic slop-tell scanning. Don't use for Next.js routing/CSP architecture (use enterprise-frontend-architect) or WCAG/performance code audits (use ui-accessibility-audit).
---

# Craft Web Design (Anti-AI-Slop Protocol)

Standardizes high-craft web UI and UX design so interfaces read like bespoke studio work rather than generic AI-generated templates.

## Workflow

1. **Establish a Distinct Aesthetic Direction & Pre-Coding Token Plan**:
   - Commit to one bold, cohesive direction before writing code: **Editorial / Print**, **Precision Hardware / Lab**, **Tactile Neo-Brutalist**, or **Warm Atelier** (inspired by Anthropic's `frontend-design`).
   - Write a compact 5-line **Design Token Plan** upfront (exact surface/ink/accent hexes, display/body/mono fonts, layout topology, and 1 signature visual motif) in `DESIGN.md` / CSS custom properties—then self-critique for restraint before coding.
2. **Replace Default Typography**:
   - Ban unstyled `Inter`, `Roboto`, `Arial`, or bare system-sans stacks as the primary display voice.
   - Pair a characterful display typeface (e.g., `Space Grotesk`, `Fraunces`, `Instrument Serif`, `Syne`) with a clean body font (`Plus Jakarta Sans`, `Newsreader`) and a technical monospace (`JetBrains Mono`) for metrics, codes, and badges.
   - Constrain reading measures (`max-w-prose` / `60ch–72ch`) and apply tight negative tracking (`tracking-tight`) on large display headings.
3. **Break Cookie-Cutter Layouts**:
   - Replace centered hero + 3 identical rounded glass cards with asymmetric split-screen heroes, hairline architectural grids, or varied-density bento compositions.
   - Alternate visual rhythm across sections (dense data/curriculum tables next to generous negative-space hero or callout bands).
4. **Enforce Color, Iconography & Interaction Discipline**:
   - Avoid generic white-background purple-to-pink gradients and heavy drop shadows on every container.
   - Use crisp `1px` hairline borders, subtle surface-step elevation, and one primary accent plus one disciplined secondary signal color.
   - Replace OS-inconsistent emoji in primary HUD badges or brand marks with custom, theme-matched SVGs constrained by explicit CSS dimensions.
   - For multi-item or destructive choices (card drafts, item swaps, exit/forfeit), favor click-to-select + a single explicit Confirm affordance (supporting multi-select counters `k/N` where needed) and clearly dim/grayscale not-ready states with explicit status pills.
5. **Verify Against Slop Tells & Run A/B Visual Gate Before Confirming Done**:
   - Run the deterministic slop scanner before finishing:
     ```bash
     python3 .agents/skills/craft-web-design/scripts/audit_design_slop.py <frontend_src_dir> --json
     ```
   - When redesigning or comparing 2 UI directions, run `playwright-local-verify`'s `ab_verify.py` (`--url-a` baseline vs `--url-b` candidate, `--fail-on-b-regression`) across desktop (`1440x900`) and mobile (`375x812`) to prove zero console errors, zero overflow, and cleaner visual hierarchy before confirming completion.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "Start coding right away with default Inter + 3 rounded cards." | Default templates create generic AI slop; lock a 5-line aesthetic & token plan first. |
| "It looks better in my head—skip `audit_design_slop.py` and A/B checks." | Always verify with `audit_design_slop.py` and desktop/mobile A/B verification before marking the task done. |

## References

- Detailed font pairings, layout patterns, and anti-slop checklists: [references/anti-slop-playbook.md](references/anti-slop-playbook.md)

## Guardrails

- Preserve accessibility (`focus-visible` rings, semantic `<button>`/`<a>`, WCAG contrast) while elevating visual craft.
- Keep edits scoped to the requested UI/UX surface without introducing unrequested dependencies.
