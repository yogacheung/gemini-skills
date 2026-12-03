---
name: house-style-voice
description: Enforces custom team voice rules, banned-word lists, and concise human-teammate tone across internal docs, release announcements, git commit messages, and PR review comments. Don't use for automated CI/PR log triage (use gh-ci-pr-loop) or academic prose editing (use de-ai-technical-writer).
---

# House Style & Team Voice

Use this skill to keep written communication—commit messages, PR reviews, release notes, incident updates, and team docs—consistent with a team's house style and sounding like a direct, helpful colleague rather than a corporate press release or chatbot.

## Loading House Rules

1. Look for a project style file first (`STYLE_GUIDE.md`, `VOICE.md`, or `docs/style-guide.md`).
2. If none exists, offer to initialize one from [resources/STYLE_GUIDE_TEMPLATE.md](resources/STYLE_GUIDE_TEMPLATE.md) and apply the default teammate rules below in the meantime.

## Default Human-Teammate Rules

- **Direct over ceremonial**: Skip filler greetings, robotic praise ("Great catch!"), and inflated sign-offs.
- **Concrete over vague**: Name the exact file, behavior, metric, or trade-off.
- **Banned corporate/bot phrasing**: Avoid `delve`, `leverage`, `utilize`, `synergy`, `seamless`, `circle back`, `unlock value`, `it is important to note`, and `hope this helps`.
- **Match channel length**:
  - **Git commits**: Imperative Conventional Commit subject (`<= 72` chars); optional short body explaining *why* (never restating the diff line by line).
  - **PR review comments**: Lead with the concrete issue or suggestion (`nit:`, `question:`, `blocking:`), cite the line/invariant, and propose a minimal fix.
  - **Release / team announcements**: Lead with what changed for users, who is affected, required action (if any), and rollback/support contact.

## Review Pass Before Output

1. Check the draft against the project's banned-word list and preferred terminology.
2. Cut any sentence that adds politeness padding without information.
3. Confirm tone is respectful, specific, and proportional (firm on correctness/security, light on style nits).
