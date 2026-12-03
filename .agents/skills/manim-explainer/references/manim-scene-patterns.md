# Manim Scene, Narration Alignment & Subtitle Muxing Patterns

Reference patterns for clean, repo-isolated Manim Community Edition (`manim`) explainer animations.

## 1. Modular Equation & Transform Scene (`explainer.py`)

```python
from manim import DOWN, UP, FadeIn, FadeOut, MathTex, Scene, Text, TransformMatchingTex, Write


class AttentionScalingScene(Scene):
    def construct(self) -> None:
        title = Text("Scaled Dot-Product Attention", font_size=36).to_edge(UP)
        raw_eq = MathTex(r"\text{score}(Q, K) = Q K^T")
        scaled_eq = MathTex(r"\text{score}(Q, K) = \frac{Q K^T}{\sqrt{d_k}}")
        caption = Text("Divide by sqrt(d_k) to stabilize softmax gradients", font_size=24).next_to(
            scaled_eq, DOWN, buff=0.8
        )

        # Beat 1 (target: 3.5s)
        self.play(FadeIn(title), Write(raw_eq), run_time=1.8)
        self.wait(1.7)

        # Beat 2 (target: 4.0s)
        self.play(TransformMatchingTex(raw_eq, scaled_eq), run_time=1.5)
        self.play(FadeIn(caption), run_time=0.8)
        self.wait(1.7)

        self.play(FadeOut(title, scaled_eq, caption), run_time=0.6)
```

## 2. Isolated Preview & Production Render Commands

Always direct `media/` artifacts to `/tmp/manim_media` to keep project repositories clean:

```bash
# Fast low-res draft (480p, 15fps)
manim -ql --media_dir /tmp/manim_media explainer.py AttentionScalingScene

# Production 1080p60 render
manim -qh --media_dir /tmp/manim_media explainer.py AttentionScalingScene

# Render a single still frame for layout inspection (-s saves last frame)
manim -ql -s --media_dir /tmp/manim_media explainer.py AttentionScalingScene
```

## 3. Muxing Narration Audio & Soft `SRT` Subtitles

```bash
# Attach narration audio + soft MP4 subtitle track (mov_text) without re-encoding video
ffmpeg -hide_banner \
  -i /tmp/manim_media/videos/explainer/1080p60/AttentionScalingScene.mp4 \
  -i /tmp/narration.wav \
  -i /tmp/narration.srt \
  -c:v copy -c:a aac -b:a 192k -c:s mov_text \
  -metadata:s:s:0 language=eng -shortest /tmp/explainer_final.mp4
```

## 4. Scene Hygiene Checklist

- [ ] No `media/` or `Tex/` artifacts written inside tracked git directories.
- [ ] Every `MathTex` string uses Python raw string syntax (`r"..."`) to avoid escape warnings.
- [ ] Beat durations match narration timestamps with `>= 0.3s` breathing room between transitions.
