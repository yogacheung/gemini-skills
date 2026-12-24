#!/usr/bin/env python3
"""Generate typed API clients (Python, TypeScript, Go) or FastMCP server stubs from a compiled API spec."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def to_snake(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_").lower() or "call_api"


def to_camel(name: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", name) if p]
    if not parts:
        return "callApi"
    return parts[0].lower() + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def to_pascal(name: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", name) if p]
    return "".join(p[:1].upper() + p[1:] for p in parts) or "ApiClient"


def render_env_example(spec: dict[str, Any]) -> str:
    lines = [f"API_BASE_URL={spec.get('primary_base_url', 'https://api.example.com')}"]
    for s in spec.get("auth_schemes", []):
        lines.append(f"{s['env_var']}=replace_me")
    return "\n".join(lines) + "\n"


def render_python_client(spec: dict[str, Any], class_name: str) -> str:
    base_url = spec.get("primary_base_url") or "https://api.example.com"
    auth_lines: list[str] = []
    for s in spec.get("auth_schemes", []):
        env = s["env_var"]
        if s["type"] == "http" and s["scheme"] == "bearer":
            auth_lines.append(f'        if token := os.getenv("{env}"):\n            headers["Authorization"] = f"Bearer {{token}}"')
        elif s["type"] == "apiKey" and s["in"] == "cookie":
            auth_lines.append(f'        if cookie := os.getenv("{env}"):\n            headers["Cookie"] = cookie')
        elif s["type"] == "apiKey" and s["in"] == "header":
            auth_lines.append(f'        if val := os.getenv("{env}"):\n            headers["{s["name"]}"] = val')
    auth_block = "\n".join(auth_lines) or "        pass"

    methods: list[str] = []
    for ep in spec.get("endpoints", []):
        fn = to_snake(ep["operation_id"])
        sig_parts = ["self"]
        for p in ep.get("path_params", []):
            sig_parts.append(f"{to_snake(p)}: str")
        if ep.get("query_params"):
            sig_parts.append("params: dict[str, Any] | None = None")
        if ep.get("request_schema"):
            sig_parts.append("payload: dict[str, Any] | None = None")
        sig = ", ".join(sig_parts)

        path_expr = ep["path"]
        for p in ep.get("path_params", []):
            path_expr = path_expr.replace(f"{{{p}}}", f"{{{to_snake(p)}}}")
        call_args = [f'"{ep["method"]}"', f'f"{path_expr}"']
        if ep.get("query_params"):
            call_args.append("params=params")
        if ep.get("request_schema"):
            call_args.append("json_body=payload")

        doc = f"{ep['method']} {ep['path']}"
        if ep.get("graphql_operation"):
            doc += f" (GraphQL: {ep['graphql_operation']})"
        methods.append(
            f'    def {fn}({sig}) -> Any:\n'
            f'        """{doc}."""\n'
            f'        return self._request({", ".join(call_args)})\n'
        )

    methods_block = "\n".join(methods) or "    pass\n"
    return f'''"""Auto-generated typed Python API client from redacted HAR spec."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx


class ApiError(RuntimeError):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"HTTP {{status_code}}: {{message}}")
        self.status_code = status_code


class {class_name}:
    def __init__(self, base_url: str | None = None, timeout: float = 20.0, max_retries: int = 3) -> None:
        self.base_url = (base_url or os.getenv("API_BASE_URL") or "{base_url}").rstrip("/")
        self.max_retries = max_retries
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout, headers=self._default_headers())

    def _default_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {{"Accept": "application/json"}}
{auth_block}
        return headers

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        for attempt in range(self.max_retries):
            resp = self._client.request(method, path, params=params, json=json_body)
            if resp.status_code == 429 and attempt + 1 < self.max_retries:
                retry_after = float(resp.headers.get("Retry-After", 2 ** attempt))
                time.sleep(min(retry_after, 30.0))
                continue
            if resp.status_code >= 500 and attempt + 1 < self.max_retries:
                time.sleep(2 ** attempt)
                continue
            if resp.status_code >= 400:
                raise ApiError(resp.status_code, resp.text[:300])
            return resp.json() if resp.content else None
        raise ApiError(503, "Exhausted retries")

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "{class_name}":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

{methods_block}'''


def render_typescript_client(spec: dict[str, Any], class_name: str) -> str:
    base_url = spec.get("primary_base_url") or "https://api.example.com"
    methods: list[str] = []
    for ep in spec.get("endpoints", []):
        fn = to_camel(ep["operation_id"])
        sig_parts: list[str] = []
        for p in ep.get("path_params", []):
            sig_parts.append(f"{to_camel(p)}: string")
        if ep.get("query_params"):
            sig_parts.append("params?: Record<string, string | number | boolean>")
        if ep.get("request_schema"):
            sig_parts.append("payload?: Record<string, unknown>")
        path_expr = ep["path"]
        for p in ep.get("path_params", []):
            path_expr = path_expr.replace(f"{{{p}}}", f"${{encodeURIComponent({to_camel(p)})}}")
        q_arg = "params" if ep.get("query_params") else "undefined"
        b_arg = "payload" if ep.get("request_schema") else "undefined"
        methods.append(
            f"  async {fn}({', '.join(sig_parts)}): Promise<unknown> {{\n"
            f"    return this.request(\"{ep['method']}\", `{path_expr}`, {q_arg}, {b_arg});\n"
            f"  }}\n"
        )
    methods_block = "\n".join(methods)
    return f'''// Auto-generated typed TypeScript API client (zero external dependencies)

export class ApiError extends Error {{
  constructor(public readonly status: number, message: string) {{
    super(`HTTP ${{status}}: ${{message}}`);
  }}
}}

export interface ClientOptions {{
  baseUrl?: string;
  headers?: Record<string, string>;
}}

export class {class_name} {{
  private readonly baseUrl: string;
  private readonly headers: Record<string, string>;

  constructor(options: ClientOptions = {{}}) {{
    this.baseUrl = (options.baseUrl ?? "{base_url}").replace(/\\/+$/, "");
    this.headers = {{ Accept: "application/json", ...options.headers }};
  }}

  private async request(
    method: string,
    path: string,
    params?: Record<string, string | number | boolean>,
    body?: Record<string, unknown>,
  ): Promise<unknown> {{
    const url = new URL(`${{this.baseUrl}}${{path}}`);
    if (params) {{
      for (const [k, v] of Object.entries(params)) url.searchParams.set(k, String(v));
    }}
    const resp = await fetch(url, {{
      method,
      headers: body ? {{ ...this.headers, "Content-Type": "application/json" }} : this.headers,
      body: body ? JSON.stringify(body) : undefined,
    }});
    if (!resp.ok) {{
      throw new ApiError(resp.status, (await resp.text()).slice(0, 300));
    }}
    const text = await resp.text();
    return text ? JSON.parse(text) : null;
  }}

{methods_block}}}
'''


def render_go_client(spec: dict[str, Any], class_name: str) -> str:
    base_url = spec.get("primary_base_url") or "https://api.example.com"
    methods: list[str] = []
    for ep in spec.get("endpoints", []):
        fn = to_pascal(ep["operation_id"])
        args = ["ctx context.Context"]
        fmt_args: list[str] = []
        path_fmt = ep["path"]
        for p in ep.get("path_params", []):
            p_var = to_camel(p)
            args.append(f"{p_var} string")
            path_fmt = path_fmt.replace(f"{{{p}}}", "%s")
            fmt_args.append(f"url.PathEscape({p_var})")
        path_expr = f'fmt.Sprintf("{path_fmt}", {", ".join(fmt_args)})' if fmt_args else f'"{path_fmt}"'
        body_arg = "body any" if ep.get("request_schema") else ""
        if body_arg:
            args.append(body_arg)
        pass_body = "body" if body_arg else "nil"
        methods.append(
            f"func (c *{class_name}) {fn}({', '.join(args)}) (map[string]any, error) {{\n"
            f"\treturn c.do(ctx, \"{ep['method']}\", {path_expr}, {pass_body})\n"
            f"}}\n"
        )
    return f'''package apiclient

import (
\t"bytes"
\t"context"
\t"encoding/json"
\t"fmt"
\t"io"
\t"net/http"
\t"net/url"
\t"os"
\t"strings"
\t"time"
)

type {class_name} struct {{
\tBaseURL    string
\tHTTPClient *http.Client
\tBearer     string
}}

func New{class_name}(baseURL string) *{class_name} {{
\tif baseURL == "" {{
\t\tbaseURL = os.Getenv("API_BASE_URL")
\t}}
\tif baseURL == "" {{
\t\tbaseURL = "{base_url}"
\t}}
\treturn &{class_name}{{
\t\tBaseURL:    strings.TrimRight(baseURL, "/"),
\t\tHTTPClient: &http.Client{{Timeout: 20 * time.Second}},
\t\tBearer:     os.Getenv("API_BEARER_TOKEN"),
\t}}
}}

func (c *{class_name}) do(ctx context.Context, method, path string, payload any) (map[string]any, error) {{
\tvar reader io.Reader
\tif payload != nil {{
\t\tb, err := json.Marshal(payload)
\t\tif err != nil {{
\t\t\treturn nil, err
\t\t}}
\t\treader = bytes.NewReader(b)
\t}}
\treq, err := http.NewRequestWithContext(ctx, method, c.BaseURL+path, reader)
\tif err != nil {{
\t\treturn nil, err
\t}}
\treq.Header.Set("Accept", "application/json")
\tif payload != nil {{
\t\treq.Header.Set("Content-Type", "application/json")
\t}}
\tif c.Bearer != "" {{
\t\treq.Header.Set("Authorization", "Bearer "+c.Bearer)
\t}}
\tresp, err := c.HTTPClient.Do(req)
\tif err != nil {{
\t\treturn nil, err
\t}}
\tdefer resp.Body.Close()
\traw, _ := io.ReadAll(resp.Body)
\tif resp.StatusCode >= 400 {{
\t\treturn nil, fmt.Errorf("HTTP %d: %s", resp.StatusCode, string(raw))
\t}}
\tvar out map[string]any
\tif len(raw) > 0 {{
\t\t_ = json.Unmarshal(raw, &out)
\t}}
\treturn out, nil
}}

{chr(10).join(methods)}'''


def render_mcp_server(spec: dict[str, Any], class_name: str) -> str:
    tools: list[str] = []
    for ep in spec.get("endpoints", []):
        fn = to_snake(ep["operation_id"])
        sig_parts = [f"{to_snake(p)}: str" for p in ep.get("path_params", [])]
        if ep.get("query_params"):
            sig_parts.append("params: dict[str, Any] | None = None")
        if ep.get("request_schema"):
            sig_parts.append("payload: dict[str, Any] | None = None")
        call_parts = [to_snake(p) for p in ep.get("path_params", [])]
        if ep.get("query_params"):
            call_parts.append("params=params")
        if ep.get("request_schema"):
            call_parts.append("payload=payload")
        tools.append(
            f'@mcp.tool()\n'
            f'def {fn}({", ".join(sig_parts)}) -> Any:\n'
            f'    """Call {ep["method"]} {ep["path"]}."""\n'
            f'    return _client.{fn}({", ".join(call_parts)})\n'
        )
    return f'''"""Auto-generated FastMCP server wrapping {class_name}."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from client import {class_name}

mcp = FastMCP("{class_name}")
_client = {class_name}()

{chr(10).join(tools)}
if __name__ == "__main__":
    mcp.run()
'''


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate typed API clients (python, typescript, go, mcp) from a har_to_spec.py JSON spec."
    )
    parser.add_argument("spec", type=Path, help="Path to compiled api_spec.json from har_to_spec.py")
    parser.add_argument("--lang", choices=["python", "typescript", "go", "mcp"], default="python")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for generated files")
    parser.add_argument("--name", default="ApiClient", help="Client class/struct name (PascalCase)")
    parser.add_argument("--json", action="store_true", help="Print machine-readable output JSON")
    args = parser.parse_args(argv)

    if not args.spec.exists():
        print(f"Error: spec file not found: {args.spec}", file=sys.stderr)
        return 1

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    class_name = to_pascal(args.name)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    written: list[str] = []
    env_file = args.out_dir / ".env.example"
    env_file.write_text(render_env_example(spec), encoding="utf-8")
    written.append(str(env_file))

    if args.lang == "python":
        f = args.out_dir / "client.py"
        f.write_text(render_python_client(spec, class_name), encoding="utf-8")
        written.append(str(f))
    elif args.lang == "typescript":
        f = args.out_dir / "client.ts"
        f.write_text(render_typescript_client(spec, class_name), encoding="utf-8")
        written.append(str(f))
    elif args.lang == "go":
        f = args.out_dir / "client.go"
        f.write_text(render_go_client(spec, class_name), encoding="utf-8")
        written.append(str(f))
    elif args.lang == "mcp":
        cf = args.out_dir / "client.py"
        cf.write_text(render_python_client(spec, class_name), encoding="utf-8")
        sf = args.out_dir / "server.py"
        sf.write_text(render_mcp_server(spec, class_name), encoding="utf-8")
        written.extend([str(cf), str(sf)])

    result = {"lang": args.lang, "class_name": class_name, "endpoints": len(spec.get("endpoints", [])), "files": written}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Generated {args.lang} client ({class_name}) for {result['endpoints']} endpoints:")
        for w in written:
            print(f"  - {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
