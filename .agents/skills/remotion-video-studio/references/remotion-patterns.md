# Remotion Composition & Render Patterns

Verified TypeScript/React patterns and CLI commands for Remotion projects.

## 1. Root Registration (`src/Root.tsx`)

```tsx
import React from "react";
import { Composition } from "remotion";
import { ProductIntro, type ProductIntroProps } from "./ProductIntro";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="ProductIntro"
    component={ProductIntro}
    durationInFrames={180}
    fps={30}
    width={1920}
    height={1080}
    defaultProps={{ title: "Release v2.0", subtitle: "Deterministic builds" } satisfies ProductIntroProps}
  />
);
```

## 2. Frame-Driven Scene (`src/ProductIntro.tsx`)

```tsx
import React from "react";
import { AbsoluteFill, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export type ProductIntroProps = { title: string; subtitle: string };

export const ProductIntro: React.FC<ProductIntroProps> = ({ title, subtitle }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const scale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const subOpacity = interpolate(frame, [20, 45], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#0f172a", justifyContent: "center", alignItems: "center" }}>
      <div style={{ transform: `scale(${scale})`, color: "#f8fafc", fontSize: 72, fontWeight: 700 }}>
        {title}
      </div>
      <Sequence from={20}>
        <div style={{ opacity: subOpacity, color: "#38bdf8", fontSize: 32, marginTop: 140 }}>
          {subtitle}
        </div>
      </Sequence>
    </AbsoluteFill>
  );
};
```

## 3. Local Preview, Still Inspection & Gated Renders

Run using the project's pinned `remotion` package (`npm exec --` or `npx --no-install`):

```bash
# Interactive local Studio preview
npm exec -- remotion studio

# Fast single-frame visual check (frame 45)
npm exec -- remotion still ProductIntro /tmp/frame45.png --frame=45

# Render H.264 MP4 (web-compatible yuv420p)
npm exec -- remotion render ProductIntro /tmp/product_intro.mp4 --codec=h264 --pixel-format=yuv420p

# Render WebM or GIF
npm exec -- remotion render ProductIntro /tmp/product_intro.webm --codec=vp9
npm exec -- remotion render ProductIntro /tmp/product_intro.gif --codec=gif
```

## 4. Pre-Render Checklist

- [ ] Every `interpolate()` call sets `extrapolateLeft`/`extrapolateRight: "clamp"` when values should stay bounded.
- [ ] Static assets live under `public/` and are loaded via `staticFile("...")`.
- [ ] Output path points to `/tmp/` or a `.gitignore`-excluded `out/` directory.
