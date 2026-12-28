# Code2Video Stacks, Nano-Code Rules & Visual Critic Rubric

## 1. Stack Selection Matrix

Run `scripts/code2video_harness.py probe --json` first, then select the leanest stack that meets the visual goal:

| Stack (`--stack`) | Best For | Key Dependencies | Preview Strategy |
|---|---|---|---|
| `blender` | Photorealistic 3D product demos, rigid-body/fluid physics, volumetric lighting, camera rigs | `blender` (`bpy`), `ffmpeg` | EEVEE or Cycles at 16–32 samples, `640x360`, frame step `4` |
| `threejs` | Interactive-grade 3D WebGL scenes, geometric visualizations, fast cross-platform rendering | `node` / browser (Playwright) or HTML capture + `ffmpeg` | Deterministic frame-stepping (`window.__renderFrame(t)`) at `640x360` |
| `python2d` | Data storytelling, procedural 2D physics, vector diagrams, algorithmic plots | `python3` (`matplotlib`/`PIL`/`cairo`), `ffmpeg` | Direct PNG sequence or piped raw RGB to `ffmpeg` at 15 fps |
| `glsl` | Procedural fractals, raymarching, fluid/plasma/audio-reactive shader art | WebGL/Canvas or `ffmpeg`/`moderngl` | Uniform `u_time` stepped over 8 preview frames |

---

## 2. Nano-Skill Coding Discipline (Token-Efficient & Editable)

Inspired by NVIDIA Research's `NVlabs/nanolize`:
1. **Single Top-Level `PARAMS` Block**: Put `FPS`, `DURATION_SEC`, `RESOLUTION`, `CAMERA_POS`, `KEY_LIGHT_ENERGY`, `PALETTE`, and `SEED` at the top of the script so post-generation tweaks are 1-line edits.
2. **Deterministic Time Function**: Drive all animation from normalized time `t = frame / total_frames` (never wall-clock `time.time()`), guaranteeing repeatable frames and parallel frame rendering.
3. **No Monolithic 800-Line Scripts**: Split into small pure helpers (`build_scene(params)`, `animate_frame(t, params)`, `render_output(params)`).
4. **Isolate Heavy Artifacts**: Write frame sequences and MP4 renders to `./renders/` or `/tmp/` (outside git-tracked skill/source directories).

---

## 3. Visual Critic Inspection Rubric

After generating `contact_sheet.png`, evaluate these 5 concrete axes and map any failure back to a specific code edit:

| Axis | Pass Criterion | Typical Code Fix |
|---|---|---|
| **Framing & Composition** | Subject centered/rule-of-thirds with `>= 10%` safe margin; never clipped by viewport edges | Adjust `PARAMS["CAMERA_POS"]` or FOV / `ortho_scale` |
| **Lighting & Contrast** | Clear separation between subject and background; no pitch-black or blown-out frames | Tune `KEY_LIGHT_ENERGY`, rim light, or background value |
| **Legibility** | Any text/labels crisp at 720p with high contrast and zero overlap | Increase font scale, darken backdrop pill, stagger timing |
| **Temporal Continuity** | Smooth transitions between shots; no sudden pops, inverted normals, or Z-fighting | Use eased interpolation (`smoothstep`) and add small Z-offset |
| **Audio / Duration Sync** | Video duration matches `render_plan.json` total duration within `±0.2s` | Align `DURATION_SEC * FPS` and FFmpeg `-shortest` muxing |
