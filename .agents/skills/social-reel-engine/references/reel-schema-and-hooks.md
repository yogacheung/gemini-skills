# Reel Schema, 9:16 Safe Zones & Hook Frameworks

## 1. Platform 9:16 Safe-Zone Map (`1080x1920`)
Keep all subtitles, hook titles, and CTAs strictly inside the central safe rectangle to avoid UI overlap on Instagram Reels, TikTok, and YouTube Shorts:

| Edge | Unsafe Zone (px) | Reason |
| :--- | :---: | :--- |
| **Top** | `0 – 250 px` | Status bar, Reels/Following tabs, search icon |
| **Bottom** | `1520 – 1920 px` (`400 px`) | Username, caption lines, audio ticker, CTA pill |
| **Right** | `930 – 1080 px` (`150 px`) | Like, Comment, Share, Bookmark vertical stack |
| **Left** | `0 – 60 px` (`60 px`) | Edge crop buffer across aspect ratios |
| **Safe Content Box** | `x: 60..930, y: 250..1520` | `870 × 1270 px` guaranteed visible across all 3 platforms |

## 2. Retention & Pacing Targets
- **Hook Window**: First `0.0 – 3.0s` must deliver a visual pattern interrupt + curiosity/proof headline (`<= 12` words).
- **Scene Cut Cadence**: Change visual shot or motion every `2.0 – 4.5s` to sustain watch-through rate.
- **Voiceover Pace**: Target `120 – 185 WPM` (2.0 – 3.1 words/sec). Flag `< 90 WPM` (too slow) or `> 210 WPM` (rushed/unreadable captions).
- **Subtitle Chunking**: Keep each on-screen caption line `<= 36` Latin chars or `<= 16` CJK chars so it wraps cleanly inside the `870 px` safe width.

## 3. Proven A/B Hook Frameworks
1. **Proof / Demo First**: Show the finished result in frame 1 (*"Watch a 6-year-old train this LEGO robot to see colors"*).
2. **Contrarian Myth-Buster**: Challenge a common belief (*"Stop paying for screen-only coding classes"*).
3. **Curiosity Gap**: Pose a fast question (*"Can a 6-year-old build real AI in 90 minutes?"*).
4. **Before / After**: Split-screen raw parts → working autonomous robot.
5. **Local Authority**: Anchor to a specific community (*"Hong Kong parents: why 6-student caps change everything"*).
