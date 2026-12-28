---
name: nano-code2video
description: Produces editable, code-driven 3D and 2D videos across Blender (bpy), Three.js/WebGL, Python 2D, and GLSL shaders using NVIDIA NVlabs/nanolize nano-skill discipline—combining a Planner shot-list, lean parameterized scene code, and a Visual Critic contact-sheet feedback loop with FFmpeg/ffprobe verification. Don't use for Manim-only math explainers (use manim-explainer), React Remotion motion graphics (use remotion-video-studio), 9:16 social campaigns (use social-reel-engine), or trimming existing raw footage (use ffmpeg-video-editor).
---

# Nano Code2Video

Generate **editable, code-centric videos** (inspired by NVIDIA Research's `NVlabs/nanolize` / `nano-code2video`) where every scene, camera path, light, and physics rule lives in lean, parameterized code rather than opaque pixel diffusion.

## When to Use
- Building 3D animated explainers, product/hardware showcases, physics visualizations, or shader/WebGL reels where camera angles, lighting, or positions must stay precisely editable in code.
- Running a deterministic **Planner -> Coder -> Visual Critic** loop with fast preview contact sheets before committing to a full high-resolution render.

## When Not to Use
- Pure Manim math/algorithm lectures -> use `manim-explainer`.
- React/TypeScript UI motion graphics -> use `remotion-video-studio`.
- Short-form 9:16 social campaigns with A/B hooks -> use `social-reel-engine`.
- Cutting/normalizing existing camera footage -> use `ffmpeg-video-editor`.

## Workflow (Planner -> Coder -> Visual Critic)

### Step 1: Probe Local Render Stack & Plan Shots (Planner)
Check installed local engines (`blender`, `ffmpeg`, `ffprobe`, `node`, `python3`) before choosing a stack, then scaffold a shot-list plan and starter scene:
```bash
python3 scripts/code2video_harness.py probe --json
python3 scripts/code2video_harness.py init render_plan.json --title "Orbiting Satellite" --stack threejs --duration 12 --fps 30 --scaffold-scene ./scene
```
Supported stacks: `blender` (`bpy`), `threejs` (WebGL/Canvas), `python2d` (Matplotlib/PIL), `glsl` (fragment shader). See [references/stacks-and-critic.md](references/stacks-and-critic.md) for stack selection rules.

### Step 2: Author Lean, Parameterized Scene Code (Coder — Nano Discipline)
Keep scene code compact, modular, and editable so visual tweaks are 1-line diffs:
- Hoist all tunable values (`CAMERA`, `LIGHTING`, `COLORS`, `TIMING`, `SEED`) into a single top-level `PARAMS` block.
- Separate geometry, animation timeline, and render setup into clean functions; pin deterministic RNG seeds.
- Run the deterministic pre-render audit before rendering:
  ```bash
  python3 scripts/code2video_harness.py audit render_plan.json --script ./scene/scene_main.py --json
  ```

### Step 3: Fast Preview Render & Visual Critic Loop (Critic)
Never jump straight to a slow 1080p/4K render on the first pass:
1. Render a fast low-res preview (e.g., `640x360`, low samples, or keyframe stills).
2. Generate a visual contact sheet and inspect it for framing, lighting contrast, clipping, overlapping labels, and temporal continuity:
   ```bash
   python3 scripts/code2video_harness.py contact-sheet preview.mp4 --output contact_sheet.png --cols 4 --rows 2 --json
   ```
3. Map each visual defect directly back to a targeted `PARAMS` or geometry edit, re-render preview, and repeat until clean.

### Step 4: Final Render & Verification (Evidence Gate)
Render at target resolution/FPS, mux optional procedural/narration audio, and verify output metadata:
```bash
python3 scripts/code2video_harness.py contact-sheet final.mp4 --output final_sheet.png --cols 4 --rows 2 --json
```
Confirm exit code `0`, target resolution/FPS/duration, non-zero frames, and clean visual inspection of `final_sheet.png`. Isolate heavy render artifacts outside tracked git paths.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "Skip the preview and render 1080p/4K right away to save a step." | Broken framing or lighting wastes minutes of GPU/CPU time; always inspect a fast low-res contact sheet first. |
| "Inline magic numbers everywhere instead of a top-level `PARAMS` block." | Hardcoded coordinates defeat code-to-video editability; hoist tunable camera, lighting, and timing values to `PARAMS`. |
| "The script exited 0, so the video must look fine." | Exit code 0 only proves no crash, not good framing or visible lighting; always generate and inspect the contact sheet. |
| "Don't probe installed tools; assume Blender or FFmpeg is present." | Missing binaries break late in the pipeline; run `probe --json` first and pick an available stack. |
