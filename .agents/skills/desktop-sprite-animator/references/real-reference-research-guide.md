# Real-Reference Research & Asset Grounding Guide

Follow this project-agnostic workflow whenever creating, redesigning, or animating characters, props, UI mascots, or visual effects—whether the subject already exists in the real world/media or is a brand-new virtual creation.

## 1. Online Research Checklist (Before Drawing or Coding)

### Case A: Existing Real-World or Published Subject
1. **Gather Visual References:** Search authoritative online sources (official media stills, photography archives, Wikimedia Commons, museum/product galleries, design turnarounds) for at least 3 angles or key states (`idle/neutral`, `primary action`, `secondary/defensive`).
2. **Study Real Motion Video:** Search online videos (slow-motion clips, official action scenes, locomotion studies) and break down:
   - **Anticipation & Settling:** How weight shifts before an action and settles afterward.
   - **Arcs & Pivots:** Which joints or hinges lead the motion (head/hips/wings/limbs) rather than rigid linear translation.
   - **Secondary Motion:** Trailing hair, cloth, cables, ripples, or orbiting components lagging slightly behind the primary body.
   - **Optical VFX Behavior:** How real sparks, smoke, reflections, and light bloom taper, brighten at the source, and dissipate without hard geometric outlines.

### Case B: Original / Virtual / Fictional Creation
Even when inventing a brand-new virtual character, creature, hologram, or sci-fi/fantasy object, **never design in a vacuum**:
1. **Decompose Into Real-World Analogs:**
   - Map each element to real references online (e.g., falcon/manta-ray slow-motion for virtual wings; silk ribbon/underwater fabric video for flowing capes; real welding arcs, aurora, or prism photography for energy VFX; real dancer/athlete posture photos for heroic silhouettes).
2. **Study Proven Visual Craft Online:**
   - Reference established art-direction, cinematography lighting (key/rim/fill separation), and animation timing principles (12 principles of animation, spring damping, easing curves).
3. **Record a 5-Line Reference Study Brief:**
   - `Subject & Type`: real/existing vs. virtual/original
   - `References Studied`: exact real image/video topics or URLs consulted
   - `Silhouette & Palette Rules`: key shapes, focal hierarchy, non-conflicting chroma key if generating raster sprites
   - `Measured Anchor Points`: exact `(x, y)` coordinates on the final asset (hands, eyes, nozzles, hinges, shield center)
   - `Motion & VFX Rules`: easing/timing profile, behind-sprite vs. foreground layers, explicit list of banned fake shapes

## 2. Building From Real Graphics & Extracting Sub-Components

1. **Prefer Real / Matching Raster & Vector Assets Over Procedural Drawings:**
   - Never fake detailed companions, vehicles, weapons, or icons using basic Canvas/SVG primitives (`ctx.arc`, `fillRect`, raw polygons, system font characters) next to high-detail artwork.
2. **Clean Sub-Component Extraction:**
   - If a high-quality reference sprite already contains a companion or prop in the exact art style, extract that connected alpha component cleanly into its own transparent sprite (crop to bounding box + tight padding + preserve antialiasing) rather than redrawing a cartoonish procedural approximation.
3. **Direct Anchor Measurement:**
   - Inspect the rendered sprite's pixel bounds or overlay temporary debug crosshairs during development to record exact `(x, y)` anchors relative to sprite center, then remove debug markers before shipping.

## 3. Anti-Fake-Graphics Audit Checklist

Before approving any rendered contact sheet or animation clip, verify every item:
- [ ] Every foreground entity and orbiting prop matches the primary artwork's visual fidelity (no flat MS-Paint circles, stick lines, or raw font symbols).
- [ ] Every beam, blade glow, reflection, or trail starts at a real measured physical emitter/edge on the sprite—never floating in empty space or slashing blindly across a torso/face.
- [ ] Background auras and spotlights sit strictly **behind** the subject silhouette with smooth radial falloff (no blocky rectangular bars).
- [ ] Particles use soft feathered bokeh or velocity-aligned tapered streaks rather than solid flat circles.
- [ ] Motion follows curved, eased, physically plausible timing observed in real video references rather than stiff linear loops.
