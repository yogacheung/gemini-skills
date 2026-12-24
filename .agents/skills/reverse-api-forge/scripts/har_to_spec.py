#!/usr/bin/env python3
"""Deterministically compile a browser HAR file into a redacted API spec and OpenAPI 3.1 JSON."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

STATIC_EXTENSIONS = {
    ".js", ".mjs", ".cjs", ".css", ".map", ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".svg", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".otf", ".mp4", ".webm", ".mp3",
    ".wav", ".ogg", ".pdf", ".zip", ".wasm", ".avif", ".bmp", ".tiff",
}

NOISE_HOST_SUBSTRINGS = (
    "google-analytics.com", "googletagmanager.com", "doubleclick.net", "googlesyndication.com",
    "facebook.net", "connect.facebook.net", "segment.io", "segment.com", "mixpanel.com",
    "amplitude.com", "sentry.io", "datadoghq.com", "hotjar.com", "intercom.io", "fullstory.com",
    "clarity.ms", "newrelic.com", "nr-data.net", "bugsnag.com", "launchdarkly.com",
    "cloudflareinsights.com", "fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net",
)

SENSITIVE_HEADER_NAMES = {
    "authorization", "proxy-authorization", "cookie", "set-cookie", "x-api-key",
    "x-auth-token", "x-csrf-token", "x-xsrf-token", "x-session-token", "x-access-token",
    "api-key", "apikey", "token",
}

SENSITIVE_KEY_RE = re.compile(
    r"(token|secret|password|passwd|apikey|api_key|auth|cookie|session|jwt|bearer|credential|ssn|credit_card)",
    re.IGNORECASE,
)

UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
INT_RE = re.compile(r"^\d{1,20}$")
OBJECT_ID_RE = re.compile(r"^[0-9a-fA-F]{24}$")
HEX_HASH_RE = re.compile(r"^[0-9a-fA-F]{16,64}$")
JWT_RE = re.compile(r"^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_static_or_noise(url: str, mime: str, host_filter: str | None) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host:
        return True
    if host_filter and host_filter.lower() not in host:
        return True
    if any(noise in host for noise in NOISE_HOST_SUBSTRINGS):
        return True
    path_lower = parsed.path.lower()
    for ext in STATIC_EXTENSIONS:
        if path_lower.endswith(ext):
            return True
    mime_lower = (mime or "").lower()
    if any(m in mime_lower for m in ("image/", "font/", "audio/", "video/", "text/css", "javascript")):
        return True
    return False


def parameterize_path(path: str) -> tuple[str, list[str]]:
    segments = [s for s in path.split("/") if s]
    out: list[str] = []
    params: list[str] = []
    param_counts: Counter[str] = Counter()

    for idx, seg in enumerate(segments):
        param_name: str | None = None
        if UUID_RE.match(seg):
            param_name = "uuid"
        elif OBJECT_ID_RE.match(seg):
            param_name = "object_id"
        elif INT_RE.match(seg):
            prev = segments[idx - 1].rstrip("s") if idx > 0 else "item"
            clean_prev = re.sub(r"[^a-zA-Z0-9_]", "", prev).lower() or "item"
            param_name = f"{clean_prev}_id"
        elif HEX_HASH_RE.match(seg):
            param_name = "hash_id"

        if param_name:
            param_counts[param_name] += 1
            if param_counts[param_name] > 1:
                param_name = f"{param_name}_{param_counts[param_name]}"
            out.append(f"{{{param_name}}}")
            params.append(param_name)
        else:
            out.append(seg)

    return "/" + "/".join(out), params


def infer_schema(value: Any, depth: int = 0) -> dict[str, Any]:
    if depth > 6:
        return {}
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, int):
        return {"type": "integer"}
    if isinstance(value, float):
        return {"type": "number"}
    if isinstance(value, str):
        if UUID_RE.match(value):
            return {"type": "string", "format": "uuid"}
        if EMAIL_RE.match(value):
            return {"type": "string", "format": "email"}
        return {"type": "string"}
    if isinstance(value, list):
        if not value:
            return {"type": "array", "items": {}}
        merged_item = infer_schema(value[0], depth + 1)
        for elem in value[1:10]:
            merged_item = merge_schemas(merged_item, infer_schema(elem, depth + 1))
        return {"type": "array", "items": merged_item}
    if isinstance(value, dict):
        props: dict[str, Any] = {}
        req: list[str] = []
        for k, v in list(value.items())[:80]:
            props[k] = infer_schema(v, depth + 1)
            if v is not None:
                req.append(k)
        schema: dict[str, Any] = {"type": "object", "properties": props}
        if req:
            schema["required"] = sorted(req)
        return schema
    return {}


def merge_schemas(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    if not a:
        return b
    if not b:
        return a
    ta = a.get("type")
    tb = b.get("type")
    if ta == tb == "object":
        props = dict(a.get("properties", {}))
        for k, v in b.get("properties", {}).items():
            props[k] = merge_schemas(props[k], v) if k in props else v
        req_a = set(a.get("required", []))
        req_b = set(b.get("required", []))
        merged: dict[str, Any] = {"type": "object", "properties": props}
        common_req = sorted(req_a & req_b)
        if common_req:
            merged["required"] = common_req
        return merged
    if ta == tb == "array":
        return {"type": "array", "items": merge_schemas(a.get("items", {}), b.get("items", {}))}
    if ta == tb:
        return a
    types: list[str] = []
    for t in (ta, tb):
        if isinstance(t, list):
            types.extend(t)
        elif isinstance(t, str):
            types.append(t)
    unique_types = sorted(set(types))
    if set(unique_types) == {"integer", "number"}:
        return {"type": "number"}
    return {"type": unique_types} if unique_types else {}


def redact_value(key: str, value: Any) -> Any:
    if isinstance(value, dict):
        return {k: redact_value(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(key, v) for v in value[:5]]
    if isinstance(value, str):
        if SENSITIVE_KEY_RE.search(key) or JWT_RE.match(value):
            return "<REDACTED>"
        if EMAIL_RE.match(value):
            return "<REDACTED_EMAIL>"
    return value


def detect_auth(headers: dict[str, str]) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    auth = headers.get("authorization", "")
    if auth:
        if auth.lower().startswith("bearer "):
            found.append({"type": "http", "scheme": "bearer", "env_var": "API_BEARER_TOKEN"})
        elif auth.lower().startswith("basic "):
            found.append({"type": "http", "scheme": "basic", "env_var": "API_BASIC_AUTH"})
        else:
            found.append({"type": "apiKey", "in": "header", "name": "Authorization", "env_var": "API_AUTH_HEADER"})
    if "cookie" in headers:
        found.append({"type": "apiKey", "in": "cookie", "name": "Cookie", "env_var": "API_COOKIE"})
    for h_name in headers:
        if h_name in ("x-api-key", "api-key", "apikey"):
            found.append({"type": "apiKey", "in": "header", "name": h_name, "env_var": "API_KEY"})
        elif "csrf" in h_name or "xsrf" in h_name:
            found.append({"type": "apiKey", "in": "header", "name": h_name, "env_var": "API_CSRF_TOKEN"})
    return found


def detect_pagination(query_keys: set[str], resp_headers: dict[str, str], resp_json: Any) -> str | None:
    if {"cursor"} & query_keys or {"next_cursor", "after", "page_token", "pageToken"} & query_keys:
        return "cursor"
    if {"page", "per_page"} <= query_keys or {"page", "limit"} <= query_keys or {"page", "pageSize"} <= query_keys:
        return "page"
    if {"offset", "limit"} <= query_keys:
        return "offset"
    if "link" in resp_headers and "rel=" in resp_headers["link"].lower():
        return "link-header"
    if isinstance(resp_json, dict):
        keys = set(resp_json.keys())
        if keys & {"nextCursor", "next_cursor", "nextPageToken", "endCursor"}:
            return "cursor"
        if keys & {"totalPages", "total_pages", "next"}:
            return "page"
    return None


def make_operation_id(method: str, path_tpl: str, gql_op: str | None) -> str:
    if gql_op:
        clean = re.sub(r"[^a-zA-Z0-9]+", "_", gql_op).strip("_")
        return f"graphql_{clean}"
    parts = [re.sub(r"[^a-zA-Z0-9]+", "_", seg.strip("{}")).strip("_") for seg in path_tpl.split("/") if seg]
    suffix = "_".join(p for p in parts if p) or "root"
    return f"{method.lower()}_{suffix}"


def parse_har(har_path: Path, host_filter: str | None = None) -> dict[str, Any]:
    raw = json.loads(har_path.read_text(encoding="utf-8"))
    entries = raw.get("log", {}).get("entries", [])

    endpoints: dict[str, dict[str, Any]] = {}
    auth_schemes: dict[str, dict[str, str]] = {}
    base_urls: Counter[str] = Counter()
    stats = {"total_entries": len(entries), "filtered_noise": 0, "api_entries": 0}

    for entry in entries:
        req = entry.get("request", {})
        resp = entry.get("response", {})
        url = req.get("url", "")
        method = (req.get("method") or "GET").upper()
        mime = (resp.get("content", {}).get("mimeType") or "").split(";")[0].strip()

        if method == "OPTIONS" or is_static_or_noise(url, mime, host_filter):
            stats["filtered_noise"] += 1
            continue

        # Keep JSON, GraphQL, form posts, or explicit /api/ paths
        parsed = urlparse(url)
        is_api_like = (
            "json" in mime.lower()
            or "/api/" in parsed.path.lower()
            or "graphql" in parsed.path.lower()
            or method in {"POST", "PUT", "PATCH", "DELETE"}
        )
        if not is_api_like:
            stats["filtered_noise"] += 1
            continue

        stats["api_entries"] += 1
        origin = f"{parsed.scheme}://{parsed.netloc}"
        base_urls[origin] += 1

        req_headers = {h["name"].lower(): h.get("value", "") for h in req.get("headers", []) if h.get("name")}
        resp_headers = {h["name"].lower(): h.get("value", "") for h in resp.get("headers", []) if h.get("name")}

        for scheme in detect_auth(req_headers):
            auth_schemes[scheme["env_var"]] = scheme

        # Parse request JSON body if present
        post_text = (req.get("postData") or {}).get("text") or ""
        req_json: Any = None
        if post_text:
            try:
                req_json = json.loads(post_text)
            except (ValueError, TypeError):
                req_json = None

        # Detect GraphQL operationName so /graphql calls split cleanly
        gql_op: str | None = None
        if isinstance(req_json, dict) and ("query" in req_json or "operationName" in req_json):
            gql_op = req_json.get("operationName") or "unnamed"

        # Parse response JSON body if present
        resp_text = (resp.get("content") or {}).get("text") or ""
        resp_json: Any = None
        if resp_text and (resp.get("content") or {}).get("encoding") != "base64":
            try:
                resp_json = json.loads(resp_text)
            except (ValueError, TypeError):
                resp_json = None

        path_tpl, path_params = parameterize_path(parsed.path or "/")
        ep_key = f"{method} {origin}{path_tpl}" + (f"#{gql_op}" if gql_op else "")

        query_map = parse_qs(parsed.query, keep_blank_values=True)
        query_keys = set(query_map.keys())
        status = int(resp.get("status") or 200)

        if ep_key not in endpoints:
            endpoints[ep_key] = {
                "operation_id": make_operation_id(method, path_tpl, gql_op),
                "method": method,
                "origin": origin,
                "path": path_tpl,
                "path_params": path_params,
                "graphql_operation": gql_op,
                "query_params": sorted(query_keys),
                "request_headers": sorted(
                    k for k in req_headers
                    if k not in SENSITIVE_HEADER_NAMES and k.startswith(("x-", "content-type", "accept"))
                ),
                "auth_required": bool(detect_auth(req_headers)),
                "pagination": detect_pagination(query_keys, resp_headers, resp_json),
                "statuses": sorted({status}),
                "request_schema": infer_schema(req_json) if req_json is not None else {},
                "response_schema": infer_schema(resp_json) if resp_json is not None else {},
                "sample_count": 1,
            }
        else:
            ep = endpoints[ep_key]
            ep["sample_count"] += 1
            ep["query_params"] = sorted(set(ep["query_params"]) | query_keys)
            ep["statuses"] = sorted(set(ep["statuses"]) | {status})
            if req_json is not None:
                ep["request_schema"] = merge_schemas(ep["request_schema"], infer_schema(req_json))
            if resp_json is not None:
                ep["response_schema"] = merge_schemas(ep["response_schema"], infer_schema(resp_json))
            if not ep["pagination"]:
                ep["pagination"] = detect_pagination(query_keys, resp_headers, resp_json)

    primary_origin = base_urls.most_common(1)[0][0] if base_urls else ""
    return {
        "schema_version": "1.0",
        "source_har": har_path.name,
        "primary_base_url": primary_origin,
        "origins": [o for o, _ in base_urls.most_common()],
        "auth_schemes": list(auth_schemes.values()),
        "stats": stats,
        "endpoints": sorted(endpoints.values(), key=lambda e: (e["path"], e["method"], e["operation_id"])),
    }


def build_openapi(spec: dict[str, Any]) -> dict[str, Any]:
    paths: dict[str, dict[str, Any]] = defaultdict(dict)
    for ep in spec["endpoints"]:
        op_path = ep["path"] + (f"#{ep['graphql_operation']}" if ep.get("graphql_operation") else "")
        method = ep["method"].lower()
        params: list[dict[str, Any]] = []
        for p in ep["path_params"]:
            params.append({"name": p, "in": "path", "required": True, "schema": {"type": "string"}})
        for q in ep["query_params"]:
            params.append({"name": q, "in": "query", "required": False, "schema": {"type": "string"}})

        op: dict[str, Any] = {
            "operationId": ep["operation_id"],
            "summary": f"{ep['method']} {op_path}",
            "parameters": params,
            "responses": {},
        }
        if ep.get("request_schema"):
            op["requestBody"] = {
                "required": True,
                "content": {"application/json": {"schema": ep["request_schema"]}},
            }
        for st in ep["statuses"]:
            op["responses"][str(st)] = {
                "description": f"HTTP {st} response",
                **(
                    {"content": {"application/json": {"schema": ep["response_schema"]}}}
                    if ep.get("response_schema") and 200 <= st < 300
                    else {}
                ),
            }
        paths[op_path][method] = op

    security_schemes: dict[str, Any] = {}
    for s in spec["auth_schemes"]:
        if s["type"] == "http":
            security_schemes[s["env_var"]] = {"type": "http", "scheme": s["scheme"]}
        else:
            security_schemes[s["env_var"]] = {"type": "apiKey", "in": s["in"], "name": s["name"]}

    return {
        "openapi": "3.1.0",
        "info": {
            "title": f"Reverse-Engineered API ({spec['primary_base_url'] or 'Captured'})",
            "version": "1.0.0",
        },
        "servers": [{"url": u} for u in spec["origins"]],
        "components": {"securitySchemes": security_schemes},
        "paths": dict(paths),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compile a browser HAR capture into a redacted API spec and OpenAPI 3.1 JSON."
    )
    parser.add_argument("har", type=Path, help="Path to input .har file")
    parser.add_argument("--host", default=None, help="Optional hostname substring filter (e.g. api.example.com)")
    parser.add_argument("--out-spec", type=Path, default=None, help="Write redacted API spec JSON to this path")
    parser.add_argument("--out-openapi", type=Path, default=None, help="Write OpenAPI 3.1 JSON to this path")
    parser.add_argument("--json", action="store_true", help="Print machine-readable summary JSON to stdout")
    args = parser.parse_args(argv)

    if not args.har.exists():
        print(f"Error: HAR file not found: {args.har}", file=sys.stderr)
        return 1

    spec = parse_har(args.har, host_filter=args.host)
    openapi = build_openapi(spec)

    if args.out_spec:
        args.out_spec.parent.mkdir(parents=True, exist_ok=True)
        args.out_spec.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    if args.out_openapi:
        args.out_openapi.parent.mkdir(parents=True, exist_ok=True)
        args.out_openapi.write_text(json.dumps(openapi, indent=2) + "\n", encoding="utf-8")

    summary = {
        "primary_base_url": spec["primary_base_url"],
        "auth_env_vars": [s["env_var"] for s in spec["auth_schemes"]],
        "endpoint_count": len(spec["endpoints"]),
        "stats": spec["stats"],
        "endpoints": [
            {
                "operation_id": e["operation_id"],
                "method": e["method"],
                "path": e["path"],
                "graphql_operation": e["graphql_operation"],
                "pagination": e["pagination"],
                "samples": e["sample_count"],
            }
            for e in spec["endpoints"]
        ],
    }

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Base URL: {summary['primary_base_url'] or '(none)'}")
        print(f"Endpoints: {summary['endpoint_count']} (from {spec['stats']['api_entries']} API calls, {spec['stats']['filtered_noise']} noise skipped)")
        print(f"Auth env vars: {', '.join(summary['auth_env_vars']) or 'none'}")
        for ep in summary["endpoints"]:
            gql = f" [{ep['graphql_operation']}]" if ep["graphql_operation"] else ""
            pag = f" (pagination: {ep['pagination']})" if ep["pagination"] else ""
            print(f"  - {ep['method']:6s} {ep['path']}{gql}{pag} -> {ep['operation_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
