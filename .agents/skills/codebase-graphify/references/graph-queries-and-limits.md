# Codebase Graphify Reference: Provenance, Queries & Limits

## 1. Edge Provenance Tags

Every edge in `.graphify/graph.json` carries a deterministic provenance tag:

| Tag | Confidence | Source |
|---|---|---|
| `EXTRACTED` | `1.0` | Explicit Python AST (`ast.Import`, `ast.ImportFrom`, `ast.ClassDef` bases) or explicit TS/JS/Go/Rust `import`/`require` statements |
| `INFERRED` | `0.7` | Cross-file symbol name reference (`calls` / `references`) matched against exported function/class/model names |

Always verify `INFERRED` edges by reading the cited `file:line` before making breaking refactors.

## 2. Structural Metrics in `GRAPH_REPORT.md`

- **God Nodes**: Top files/symbols ranked by total degree (`in_degree + out_degree`). High in-degree nodes are high-blast-radius hubs—always run `impact` before modifying them.
- **Bridge Nodes**: Nodes with edges spanning 2+ distinct directory/subsystem clusters. Ideal entry points for architectural and security reviews.
- **Subsystem Clusters**: Directory-anchored module groupings summarizing internal cohesion vs. external coupling.

## 3. Supported Languages (Zero External Dependencies)

- **Python** (`.py`): Full stdlib `ast` parsing (imports, classes, bases, functions, calls).
- **TypeScript / JavaScript** (`.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs`): ES/CJS `import`/`require`, exported functions/classes, symbol calls.
- **Go / Rust** (`.go`, `.rs`): `import`/`use` statements, `func`/`fn`/`struct` declarations.
- **Prisma / SQL** (`.prisma`, `.sql`): `model` / `CREATE TABLE` definitions linked to referencing source files.

## 4. Hygiene & Limits
- Never commit `.graphify/` outputs to version control unless explicitly requested; add `.graphify/` to `.gitignore` or use `--out /tmp/graphify`.
- Re-run `build` after major structural refactors or branch merges so `graph.json` stays current.
