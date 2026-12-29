#!/usr/bin/env python3
"""Zero-LLM deterministic codebase knowledge graph compiler & query CLI (codebase-graphify)."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git", ".graphify", "node_modules", ".next", ".venv", "venv",
    "__pycache__", "dist", "build", "target", ".pytest_cache", "coverage",
}

CODE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".prisma", ".sql",
}

TS_IMPORT_RE = re.compile(r"""(?:import\s+.*?\s+from\s+|require\s*\(\s*)['"]([^'"]+)['"]""")
TS_DECL_RE = re.compile(r"""^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|class|interface|type)\s+([A-Za-z_][A-Za-z0-9_]*)""")
GO_DECL_RE = re.compile(r"""^\s*(?:func\s+(?:\([^)]+\)\s+)?|type\s+)([A-Za-z_][A-Za-z0-9_]*)""")
RS_DECL_RE = re.compile(r"""^\s*(?:pub\s+)?(?:async\s+)?(?:fn|struct|enum|trait)\s+([A-Za-z_][A-Za-z0-9_]*)""")
PRISMA_MODEL_RE = re.compile(r"""^\s*model\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{""")
SQL_TABLE_RE = re.compile(r"""(?i)^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"']?([A-Za-z_][A-Za-z0-9_]*)""")


def cluster_of(rel_path: str) -> str:
    parts = Path(rel_path).parts
    if len(parts) <= 1:
        return "root"
    if len(parts) >= 3 and parts[0] in ("apps", "packages", "services", "src"):
        return f"{parts[0]}/{parts[1]}"
    return parts[0]


def parse_python(fpath: Path, rel: str) -> tuple[list[dict[str, Any]], list[str], set[str]]:
    symbols: list[dict[str, Any]] = []
    imports: list[str] = []
    calls: set[str] = set()
    try:
        src = fpath.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=rel)
    except (OSError, SyntaxError):
        return symbols, imports, calls

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                symbols.append({"name": node.name, "kind": "function", "line": node.lineno})
        elif isinstance(node, ast.ClassDef):
            symbols.append({"name": node.name, "kind": "class", "line": node.lineno})
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.add(node.func.attr)
    return symbols, imports, calls


def parse_generic(fpath: Path, rel: str) -> tuple[list[dict[str, Any]], list[str], set[str]]:
    symbols: list[dict[str, Any]] = []
    imports: list[str] = []
    calls: set[str] = set()
    ext = fpath.suffix.lower()
    try:
        lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return symbols, imports, calls

    for lineno, line in enumerate(lines, start=1):
        if ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
            for m in TS_IMPORT_RE.finditer(line):
                imports.append(m.group(1))
            if dm := TS_DECL_RE.match(line):
                symbols.append({"name": dm.group(1), "kind": "symbol", "line": lineno})
        elif ext == ".go":
            if dm := GO_DECL_RE.match(line):
                symbols.append({"name": dm.group(1), "kind": "symbol", "line": lineno})
        elif ext == ".rs":
            if dm := RS_DECL_RE.match(line):
                symbols.append({"name": dm.group(1), "kind": "symbol", "line": lineno})
        elif ext == ".prisma":
            if dm := PRISMA_MODEL_RE.match(line):
                symbols.append({"name": dm.group(1), "kind": "model", "line": lineno})
        elif ext == ".sql":
            if dm := SQL_TABLE_RE.match(line):
                symbols.append({"name": dm.group(1), "kind": "table", "line": lineno})

        for cm in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]{2,})\s*\(", line):
            calls.add(cm.group(1))

    return symbols, imports, calls


def build_graph(repo_root: Path) -> dict[str, Any]:
    root = repo_root.resolve()
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        cur = Path(dirpath)
        for fn in sorted(filenames):
            if fn.startswith("."):
                continue
            fp = cur / fn
            if fp.suffix.lower() in CODE_EXTS:
                files.append(fp)

    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []
    edge_seen: set[tuple[str, str, str]] = set()
    file_by_stem: dict[str, list[str]] = defaultdict(list)
    symbol_owners: dict[str, list[str]] = defaultdict(list)
    file_imports: dict[str, list[str]] = {}
    file_calls: dict[str, set[str]] = {}

    def add_edge(src: str, dst: str, rel_type: str, provenance: str) -> None:
        if src == dst:
            return
        key = (src, dst, rel_type)
        if key in edge_seen:
            return
        edge_seen.add(key)
        edges.append({"source": src, "target": dst, "type": rel_type, "provenance": provenance})

    for fp in files:
        rel = fp.relative_to(root).as_posix()
        cl = cluster_of(rel)
        nodes[rel] = {
            "id": rel,
            "kind": "file",
            "file": rel,
            "line": 1,
            "cluster": cl,
            "symbols": [],
        }
        file_by_stem[fp.stem.lower()].append(rel)

        syms, imps, calls = parse_python(fp, rel) if fp.suffix.lower() == ".py" else parse_generic(fp, rel)
        file_imports[rel] = imps
        file_calls[rel] = calls
        for sym in syms:
            nodes[rel]["symbols"].append(sym)
            if len(sym["name"]) >= 4:
                symbol_owners[sym["name"]].append(rel)

    # 1. Resolve EXTRACTED import edges
    for src, imps in file_imports.items():
        src_parent = Path(src).parent
        for imp in imps:
            if imp.startswith("."):
                cand_base = (src_parent / imp).as_posix()
                cand_stem = Path(imp).stem.lower()
                for target in file_by_stem.get(cand_stem, []):
                    if target.startswith(cand_base.lstrip("./")) or Path(target).stem.lower() == cand_stem:
                        add_edge(src, target, "imports", "EXTRACTED")
                        break
            else:
                tail = imp.split(".")[-1].split("/")[-1].lower()
                targets = file_by_stem.get(tail, [])
                if len(targets) == 1:
                    add_edge(src, targets[0], "imports", "EXTRACTED")

    # 2. Resolve INFERRED unique-symbol call/reference edges
    for src, calls in file_calls.items():
        for cname in calls:
            owners = symbol_owners.get(cname, [])
            if len(owners) == 1 and owners[0] != src:
                add_edge(src, owners[0], "calls", "INFERRED")

    # 3. Compute degrees, God Nodes, Bridge Nodes, and Clusters
    in_deg: Counter[str] = Counter()
    out_deg: Counter[str] = Counter()
    cross_clusters: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        out_deg[e["source"]] += 1
        in_deg[e["target"]] += 1
        c1 = nodes[e["source"]]["cluster"]
        c2 = nodes[e["target"]]["cluster"]
        if c1 != c2:
            cross_clusters[e["source"]].add(c2)
            cross_clusters[e["target"]].add(c1)

    clusters: Counter[str] = Counter()
    for nid, nd in nodes.items():
        nd["in_degree"] = in_deg[nid]
        nd["out_degree"] = out_deg[nid]
        nd["degree"] = in_deg[nid] + out_deg[nid]
        clusters[nd["cluster"]] += 1

    god_nodes = sorted(nodes.values(), key=lambda x: (-x["degree"], -x["in_degree"], x["id"]))[:10]
    bridge_nodes = sorted(
        (
            {"id": nid, "cluster": nodes[nid]["cluster"], "connected_clusters": sorted(cs), "degree": nodes[nid]["degree"]}
            for nid, cs in cross_clusters.items()
        ),
        key=lambda x: (-len(x["connected_clusters"]), -x["degree"], x["id"]),
    )[:10]

    return {
        "schema_version": "1.0",
        "repo_root": str(root),
        "summary": {
            "total_files": len(nodes),
            "total_edges": len(edges),
            "extracted_edges": sum(1 for e in edges if e["provenance"] == "EXTRACTED"),
            "inferred_edges": sum(1 for e in edges if e["provenance"] == "INFERRED"),
            "clusters": dict(clusters.most_common()),
        },
        "god_nodes": [{"id": g["id"], "cluster": g["cluster"], "in_degree": g["in_degree"], "out_degree": g["out_degree"]} for g in god_nodes],
        "bridge_nodes": bridge_nodes,
        "nodes": list(nodes.values()),
        "edges": edges,
    }


def render_report_md(graph: dict[str, Any]) -> str:
    s = graph["summary"]
    lines = [
        "# Codebase Graph Report",
        "",
        f"- **Files indexed**: {s['total_files']}",
        f"- **Edges**: {s['total_edges']} (`EXTRACTED={s['extracted_edges']}`, `INFERRED={s['inferred_edges']}`)",
        f"- **Subsystem clusters**: {len(s['clusters'])}",
        "",
        "## Top God Nodes (Highest Connectivity)",
        "",
        "| Node | Cluster | Upstream Callers (`in`) | Dependencies (`out`) |",
        "|---|---|---:|---:|",
    ]
    for g in graph["god_nodes"]:
        lines.append(f"| `{g['id']}` | `{g['cluster']}` | {g['in_degree']} | {g['out_degree']} |")
    lines.extend(["", "## Cross-Cluster Bridge Nodes", ""])
    if graph["bridge_nodes"]:
        for b in graph["bridge_nodes"]:
            lines.append(f"- `{b['id']}` (`{b['cluster']}`) -> bridges {', '.join(f'`{c}`' for c in b['connected_clusters'])}")
    else:
        lines.append("- None detected.")
    lines.extend(["", "## Subsystem Clusters", ""])
    for cname, cnt in s["clusters"].items():
        lines.append(f"- `{cname}`: {cnt} files")
    return "\n".join(lines) + "\n"


def match_nodes(graph: dict[str, Any], term: str) -> list[dict[str, Any]]:
    q = term.lower()
    exact = [n for n in graph["nodes"] if n["id"].lower() == q]
    if exact:
        return exact
    matches: list[dict[str, Any]] = []
    for n in graph["nodes"]:
        if q in n["id"].lower() or any(q in sym["name"].lower() for sym in n.get("symbols", [])):
            matches.append(n)
    return matches


def cmd_query(graph: dict[str, Any], term: str) -> dict[str, Any]:
    hits = match_nodes(graph, term)
    out = []
    for n in hits[:15]:
        nid = n["id"]
        callers = [e["source"] for e in graph["edges"] if e["target"] == nid]
        deps = [e["target"] for e in graph["edges"] if e["source"] == nid]
        matching_syms = [s for s in n.get("symbols", []) if term.lower() in s["name"].lower()]
        out.append({
            "id": nid,
            "cluster": n["cluster"],
            "matching_symbols": matching_syms[:10],
            "upstream_callers": sorted(set(callers)),
            "downstream_deps": sorted(set(deps)),
        })
    return {"query": term, "match_count": len(hits), "matches": out}


def cmd_path(graph: dict[str, Any], src_term: str, dst_term: str) -> dict[str, Any]:
    srcs = match_nodes(graph, src_term)
    dsts = match_nodes(graph, dst_term)
    if not srcs or not dsts:
        return {"status": "not_found", "from": src_term, "to": dst_term, "path": []}
    start = srcs[0]["id"]
    goal = dsts[0]["id"]
    adj: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for e in graph["edges"]:
        adj[e["source"]].append((e["target"], f"--{e['type']}({e['provenance']})-->"))
        adj[e["target"]].append((e["source"], f"<--{e['type']}({e['provenance']})--"))
    q: deque[list[tuple[str, str]]] = deque([[(start, "START")]])
    seen = {start}
    while q:
        trail = q.popleft()
        cur = trail[-1][0]
        if cur == goal:
            return {"status": "found", "from": start, "to": goal, "hops": len(trail) - 1, "path": [{"node": n, "via": v} for n, v in trail]}
        for nxt, via in adj.get(cur, []):
            if nxt not in seen:
                seen.add(nxt)
                q.append(trail + [(nxt, via)])
    return {"status": "no_path", "from": start, "to": goal, "path": []}


def cmd_impact(graph: dict[str, Any], target_term: str, depth: int) -> dict[str, Any]:
    hits = match_nodes(graph, target_term)
    if not hits:
        return {"status": "not_found", "target": target_term, "impacted": []}
    root_id = hits[0]["id"]
    rev_adj: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for e in graph["edges"]:
        rev_adj[e["target"]].append((e["source"], e["provenance"]))

    visited: dict[str, dict[str, Any]] = {}
    q: deque[tuple[str, int]] = deque([(root_id, 0)])
    while q:
        cur, d = q.popleft()
        if d >= depth:
            continue
        for caller, prov in rev_adj.get(cur, []):
            if caller == root_id or caller in visited:
                continue
            visited[caller] = {"node": caller, "distance": d + 1, "provenance": prov}
            q.append((caller, d + 1))

    impacted = sorted(visited.values(), key=lambda x: (x["distance"], x["node"]))
    return {"status": "ok", "target": root_id, "depth": depth, "impacted_count": len(impacted), "impacted": impacted}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="graphify_repo.py",
        description="Zero-LLM deterministic structural codebase knowledge graph (build, query, path, impact).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("build", help="Build .graphify/graph.json and GRAPH_REPORT.md for a repository.")
    p_b.add_argument("repo", nargs="?", default=".", help="Repository directory to index.")
    p_b.add_argument("--out", default=".graphify", help="Output directory (default: .graphify).")
    p_b.add_argument("--json", action="store_true", help="Emit JSON summary.")

    p_q = sub.add_parser("query", help="Query a symbol or file for callers and dependencies.")
    p_q.add_argument("graph", help="Path to graph.json.")
    p_q.add_argument("term", help="File path or symbol name.")
    p_q.add_argument("--json", action="store_true")

    p_p = sub.add_parser("path", help="Find shortest dependency path between two nodes.")
    p_p.add_argument("graph", help="Path to graph.json.")
    p_p.add_argument("src", help="Source file or symbol.")
    p_p.add_argument("dst", help="Target file or symbol.")
    p_p.add_argument("--json", action="store_true")

    p_i = sub.add_parser("impact", help="Compute upstream blast radius (callers) up to depth N.")
    p_i.add_argument("graph", help="Path to graph.json.")
    p_i.add_argument("target", help="File or symbol to modify.")
    p_i.add_argument("--depth", type=int, default=2, help="Max upstream hop depth (default: 2).")
    p_i.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.cmd == "build":
        repo = Path(args.repo)
        if not repo.is_dir():
            print(f"Error: repo directory not found: {repo}", file=sys.stderr)
            return 2
        g = build_graph(repo)
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "graph.json").write_text(json.dumps(g, indent=2) + "\n", encoding="utf-8")
        (out_dir / "GRAPH_REPORT.md").write_text(render_report_md(g), encoding="utf-8")
        if args.json:
            print(json.dumps({"status": "pass", "out_dir": str(out_dir), "summary": g["summary"], "god_nodes": g["god_nodes"][:5]}, indent=2))
        else:
            s = g["summary"]
            print(f"Graphify PASS: {s['total_files']} files, {s['total_edges']} edges (EXTRACTED={s['extracted_edges']}, INFERRED={s['inferred_edges']}) -> {out_dir}")
        return 0

    g_path = Path(args.graph)
    if not g_path.is_file():
        print(f"Error: graph.json not found: {g_path}", file=sys.stderr)
        return 2
    graph = json.loads(g_path.read_text(encoding="utf-8"))

    if args.cmd == "query":
        res = cmd_query(graph, args.term)
        print(json.dumps(res, indent=2) if args.json else f"Query '{args.term}': {res['match_count']} match(es)")
        return 0
    if args.cmd == "path":
        res = cmd_path(graph, args.src, args.dst)
        print(json.dumps(res, indent=2) if args.json else f"Path {res['from']} -> {res['to']}: {res['status']} (hops={res.get('hops', '-')})")
        return 0
    if args.cmd == "impact":
        res = cmd_impact(graph, args.target, args.depth)
        print(json.dumps(res, indent=2) if args.json else f"Impact '{res['target']}' (depth={args.depth}): {res.get('impacted_count', 0)} upstream caller(s)")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
