# Storyboard JSON Schema & Reference

This reference documents the JSON formats consumed by `render_title_cards.py` and `build_montage.py`.

## 1. Title Cards Spec (`cards.json`)

```json
[
  {
    "filename": "card_title.png",
    "badge": "EVENT SERIES",
    "title": "梅窩陀螺大賽",
    "subtitle": "2026年11月21日",
    "footer": "14位小選手・小組賽・淘汰賽",
    "accent1": [1.0, 0.45, 0.10],
    "accent2": [0.10, 0.68, 1.0],
    "is_outro": false
  }
]
```

## 2. Storyboard Spec (`storyboard.json`)

```json
{
  "fps": 30,
  "xfade_duration": 0.7,
  "batch_size": 10,
  "bgm": {
    "source": "/path/to/music_or_example.mp4",
    "start": 17.2,
    "end": 84.5,
    "delay_sec": 9.3,
    "fade_in": 1.5,
    "fade_out": 3.5,
    "volume": 0.52,
    "loop_crossfade": 2.5
  },
  "segments": [
    {
      "type": "intro",
      "path": "/path/to/Intro.mp4",
      "duration": 10.0,
      "start": 0.0,
      "volume": 1.0
    },
    {
      "type": "card",
      "path": "/tmp/montage_build/cards/card_title.png",
      "duration": 4.5,
      "motion": "zoom_in",
      "transition": "fadewhite"
    },
    {
      "type": "photo",
      "path": "/path/to/photo.jpg",
      "duration": 3.8,
      "motion": "pan_right",
      "transition": "dissolve"
    },
    {
      "type": "video",
      "path": "/path/to/clip.mp4",
      "duration": 10.0,
      "start": 5.0,
      "volume": 0.45,
      "transition": "smoothleft"
    }
  ]
}
```

### Segment Types
- `intro`: Full-bleed `1920x1080` upscale with original audio preserved at `volume` (default `1.0`).
- `card`: Static `1920x1080` title/chapter graphic with gentle supersampled Ken Burns zoom (`zoom_in`, `zoom_out`).
- `photo`: Automatically detects aspect ratio—widescreen (`>= 1.65`) renders full-bleed `3840x2160` Ken Burns; portrait or `4:3` composites onto a blurred full-bleed background before Ken Burns so heads/edges are never cropped and black bars never appear.
- `video`: Auto-rotates via FFmpeg, composites onto a blurred `1920x1080` background for portrait clips (transparent pass-through for 16:9), applies `highpass=f=120` to keep cheers/action crisp, and mixes at `volume` (typically `0.40–0.50`).

### Recommended `xfade` Transitions
- `fadewhite`: Energetic flash out of an explosive intro or into an animated outro.
- `dissolve` / `fade`: Clean, natural cuts between photos and action clips.
- `smoothleft` / `smoothright`: Rhythmic directional flow across photo series or match highlights.
- `circleopen`: Dramatic reveal into overhead action shots.
- `wipeleft` / `fadeblack`: Clear act boundaries before chapter cards.

### Ken Burns Motions (`motion`)
- `zoom_in`: `1.00 → 1.07` centered zoom.
- `zoom_out`: `1.07 → 1.00` centered zoom.
- `pan_right` / `pan_left`: Smooth horizontal drift at `1.07x` scale.
