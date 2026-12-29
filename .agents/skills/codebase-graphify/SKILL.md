---
name: codebase-graphify
description: Builds a zero-LLM, deterministic structural codebase knowledge graph (Python AST + TS/JS/Go/Rust/Prisma/SQL imports & calls) outputting graph.json, GRAPH_REPORT.md (god nodes, bridges, clusters), and instant query/path/impact lookups to cut navigation tokens on medium-to-large repos (>=15 files). Don't use for tiny repos (<15 files), reading PDFs/images (use native read_file), or conceptual mind maps (use study-visual-forge).
---

# Codebase Graphify

Compile medium-to-large repositories (`>= 15` source files) into a **local, zero-LLM structural knowledge graph** (inspired by `Graphify-Labs/graphify`) so coding agents trace callers, dependency paths, god nodes, and PR blast radius in 1 command instead of burning tokens on blind `grep`/`read` loops.

## When to Use
- Onboarding onto or refactoring a medium/large codebase (`>= 15` files) with many cross-module imports or call chains.
- Running blast-radius / upstream-caller `impact` analysis before editing shared code (`gemini-strict-exec`) or reviewing PRs (`code-security-reviewer`).
- Tracing the shortest dependency `path` between two modules during root-cause debugging (`systematic-debugging`).

## When Not to Use (Avoid Duplicating Native Gemini)
- Tiny repositories (`< 15` files) -> native `grep` / `read_file` is faster and cheaper.
- Reading PDFs, DOCX, spreadsheets, images, or video -> use Gemini's native `read_file` (never burn LLM passes building doc graphs).
- Educational mind maps or study flashcards -> use `study-visual-forge`.

## Workflow

### Step 1: Build the Local Structural Graph (0 LLM Tokens)
Run the zero-dependency Python compiler to generate `.graphify/graph.json` and `.graphify/GRAPH_REPORT.md`:
```bash
python3 .agents/skills/codebase-graphify/scripts/graphify_repo.py build . --out .graphify --json
```
Extracts `EXTRACTED` (AST/import) and `INFERRED` (cross-file symbol call) edges, subsystem clusters, top **God Nodes** (highest degree hubs), and **Bridge Nodes** (cross-cluster connectors).

### Step 2: Query Instead of Blind Grepping
Read `.graphify/GRAPH_REPORT.md` first, then run targeted structural queries before opening specific line ranges:
```bash
# Find definition, upstream callers, and downstream dependencies of a symbol/file
python3 .agents/skills/codebase-graphify/scripts/graphify_repo.py query .graphify/graph.json "AuthService" --json

# Trace shortest dependency path between two modules or symbols
python3 .agents/skills/codebase-graphify/scripts/graphify_repo.py path .graphify/graph.json "server.ts" "schema.prisma" --json

# Compute upstream blast radius (depth 2) before editing a file or symbol
python3 .agents/skills/codebase-graphify/scripts/graphify_repo.py impact .graphify/graph.json "apps/api/src/server.ts" --depth 2 --json
```
See [references/graph-queries-and-limits.md](references/graph-queries-and-limits.md) for provenance tags (`EXTRACTED` vs `INFERRED`), incremental refresh, and `.gitignore` hygiene.

### Step 3: Verify & Keep Repo Clean (Evidence Gate)
- Add `.graphify/` to `.gitignore` (or write to `/tmp/graphify-out`) so generated graph artifacts are never accidentally committed.
- Confirm `build` reports `nodes > 0`, cite exact `query`/`impact` node counts when scoping edits or reviews, and always verify final edits with real tests.

## Anti-Rationalization Table

| Excuse | Rebuttal |
|---|---|
| "I'll build a graph on this 6-file repo anyway." | Small repos fit cleanly in direct reads; skip `codebase-graphify` below ~15 files. |
| "I'll read 20 whole files manually instead of running `impact`." | Whole-file dumping causes context rot; run `impact` first, then read only the exact upstream line ranges. |
| "Treat `INFERRED` edges as 100% guaranteed runtime calls." | `INFERRED` name-matched edges can have ambiguity; confirm critical call paths by reading the cited `file:line`. |
