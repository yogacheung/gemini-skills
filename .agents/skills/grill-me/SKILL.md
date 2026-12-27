---
name: grill-me
description: Stress-tests a plan, design, product idea, or decision through stateless frontier-round interviews—mapping dependent decisions as a tree, researching discoverable facts itself, and presenting each round with numbered ❓ questions and recommended ➡️ defaults until shared understanding is confirmed. Don't use for repo-tracked multi-phase build orchestration (use project-kickoff-orchestrator), full document drafting (use doc-coauthoring-flow), or direct bug fixes (use gemini-strict-exec).
license: MIT
---

# Grill Me — Stateless Design-Tree Interview

Resolve ambiguity **before** writing code, specs, or plans. This skill is **stateless** (no repo required, writes no files) and works for both software and non-code decisions.

## Core Protocol

### 1. Facts vs. Decisions Split
- **Discoverable facts are your job:** Before asking anything, inspect local files, git history, configs, or docs to answer what can be verified directly. Never ask the user for information you can look up.
- **Decisions belong to the user:** Ask only about goals, trade-offs, constraints, priorities, and design choices. Wait for the user's answer before assuming.

### 2. Map a Design Tree & Ask in Frontier Rounds
- Mentally map the problem as a **tree of dependent decisions**.
- In each round, ask **every question whose prerequisites are already settled** (the current *frontier*) together—do **not** drip-feed independent questions one at a time, and do **not** ask dependent questions before their parent decision is settled.
- If the user's global instructions say *"When grilling, ask one question at a time"*, follow that override instead.

### 3. Fixed Question Format (`❓` / `➡️`)
Format every question inside a round so the user can reply concisely by number (e.g., `"1 yes, 2 option B, 3 no because..."`):

```text
1. ❓ <Short Decision Title>
   <1–2 sentences framing the trade-off and options>
   ➡️ <Recommended answer and 1-line reason>
```

- **Avoid the "yes-to-all" trap:** Phrase every question neutrally and ensure the `➡️` recommendation answers *yes* to the option it endorses—never pair a negatively phrased question with an ambiguous `"➡️ Yes"`.

### 4. Grillable vs. Ungrillable Questions
- If a decision cannot be answered cleanly in words (e.g., visual feel, layout hierarchy, animation pacing), **stop grilling** that branch, build a tiny throwaway prototype (or wireframe/snippet) to react to, then return and close the branch in one line.

### 5. Exit & Shared-Understanding Gate
Stop **only** when:
1. The decision frontier is empty (no unresolved branches remain), **and**
2. You present a concise **Locked Decisions** bullet summary (decisions, non-goals, key constraints) and the **user confirms shared understanding**.

Do **not** edit project files, scaffold repos, or start implementation until that confirmation arrives.
