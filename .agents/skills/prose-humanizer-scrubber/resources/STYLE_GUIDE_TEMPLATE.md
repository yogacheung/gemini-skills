# Team House Style & Voice Guide

Customize this template and place it at `STYLE_GUIDE.md` in your repository root.

## 1. Voice Pillars

- **Tone**: Direct, calm, peer-to-peer engineering voice.
- **Clarity**: Prefer short active sentences; lead with the conclusion or action.
- **Honesty**: State trade-offs, limitations, and unknowns plainly.

## 2. Banned Words & Phrases

Replace or delete these across docs, announcements, commits, and PR comments:
- `delve`, `leverage`, `utilize`, `synergy`, `seamless`, `game-changing`, `robust` (without specifics)
- `it is worth noting`, `in today's landscape`, `hope this helps`, `happy to help`

## 3. Preferred Terminology

| Use | Avoid | Notes |
| :--- | :--- | :--- |
| `use` | `utilize`, `leverage` | Plain verb |
| `sign in` | `log into`, `authenticate into` | User-facing UI/docs |
| `workspace` | `environment` (when referring to repo) | Keep terms consistent |

## 4. Channel Conventions

- **Git Commits**: `<type>(<scope>): <imperative summary <= 72 chars>` (types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`).
- **PR Reviews**: Prefix comments with `blocking:`, `suggestion:`, `question:`, or `nit:`.
- **Release Notes**: Structure as **What changed**, **Impact / Action needed**, **Links / Owners**.
