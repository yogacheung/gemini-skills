#!/usr/bin/env python3
"""Validate MCP server config and tool manifest JSON files for security and schema hygiene."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

VERSION_PIN_NPM_RE = re.compile(r"@\d+\.\d+(?:\.\d+)?(?:[-+][A-Za-z0-9.]+)?$")
VERSION_PIN_PY_RE = re.compile(r"==\d+\.\d+(?:\.\d+)?")
BROAD_PERM_RE = re.compile(r"(?:^\*$|:?\*$|^(?:admin|root|superuser|all|full_access)$|^shell:)", re.IGNORECASE)
SECRET_KEY_NAME_RE = re.compile(r"(?:SECRET|TOKEN|API_KEY|PASSWORD|PRIVATE_KEY)", re.IGNORECASE)


def _is_env_placeholder(val: str) -> bool:
    s = val.strip()
    return (
        not s
        or (s.startswith("${") and s.endswith("}"))
        or (s.startswith("<") and s.endswith(">"))
        or s.startswith("$")
    )


def validate_manifest(data: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []

    # 1. Validate mcpServers entries (if present)
    servers = data.get("mcpServers")
    if isinstance(servers, dict):
        for name, cfg in servers.items():
            if not isinstance(cfg, dict):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "INVALID_SERVER_CONFIG",
                        "location": f"mcpServers.{name}",
                        "message": "Server config must be a JSON object.",
                    }
                )
                continue

            cmd = str(cfg.get("command", "")).strip()
            args = cfg.get("args") or []
            if not isinstance(args, list):
                args = []
            str_args = [str(a) for a in args]

            # Check unpinned npx / uvx package runners
            if cmd in ("npx", "pnpx", "bunx"):
                pkg_args = [a for a in str_args if not a.startswith("-")]
                if not pkg_args:
                    findings.append(
                        {
                            "severity": "MEDIUM",
                            "rule": "MISSING_RUNNER_PACKAGE",
                            "location": f"mcpServers.{name}.args",
                            "message": f"'{cmd}' command is missing a package argument.",
                        }
                    )
                else:
                    pkg = pkg_args[0]
                    if pkg.endswith("@latest") or not VERSION_PIN_NPM_RE.search(pkg):
                        findings.append(
                            {
                                "severity": "HIGH",
                                "rule": "UNPINNED_NPX_PACKAGE",
                                "location": f"mcpServers.{name}.args",
                                "message": f"Unpinned package '{pkg}' in '{cmd}'; pin an exact version (e.g., pkg@1.2.3).",
                            }
                        )
            elif cmd == "uvx":
                pkg_args = [a for a in str_args if not a.startswith("-")]
                if pkg_args and not VERSION_PIN_PY_RE.search(pkg_args[0]):
                    findings.append(
                        {
                            "severity": "HIGH",
                            "rule": "UNPINNED_UVX_PACKAGE",
                            "location": f"mcpServers.{name}.args",
                            "message": f"Unpinned package '{pkg_args[0]}' in 'uvx'; pin with 'pkg==1.2.3'.",
                        }
                    )

            # Check overly broad filesystem root argument
            for arg in str_args:
                if arg in ("/", "/*", "~", "$HOME"):
                    findings.append(
                        {
                            "severity": "HIGH",
                            "rule": "OVERLY_BROAD_PATH_SCOPE",
                            "location": f"mcpServers.{name}.args",
                            "message": f"Argument '{arg}' exposes root or home directory; scope to a project folder.",
                        }
                    )

            # Check permissions / scopes arrays
            for field in ("permissions", "scopes"):
                perms = cfg.get(field)
                if isinstance(perms, list):
                    for perm in perms:
                        p_str = str(perm).strip()
                        if BROAD_PERM_RE.search(p_str):
                            findings.append(
                                {
                                    "severity": "HIGH",
                                    "rule": "OVERLY_BROAD_PERMISSION",
                                    "location": f"mcpServers.{name}.{field}",
                                    "message": f"Overly broad permission '{p_str}'; apply least-privilege scopes.",
                                }
                            )

            # Check hardcoded secrets in env block
            env_map = cfg.get("env")
            if isinstance(env_map, dict):
                for ek, ev in env_map.items():
                    if SECRET_KEY_NAME_RE.search(str(ek)) and isinstance(ev, str) and not _is_env_placeholder(ev):
                        findings.append(
                            {
                                "severity": "HIGH",
                                "rule": "HARDCODED_MCP_ENV_SECRET",
                                "location": f"mcpServers.{name}.env.{ek}",
                                "message": f"Hardcoded secret literal in env '{ek}'; use a runtime env placeholder instead.",
                            }
                        )

    # 2. Validate tools array (if present)
    tools = data.get("tools")
    if isinstance(tools, list):
        for idx, tool in enumerate(tools):
            loc = f"tools[{idx}]"
            if not isinstance(tool, dict):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "INVALID_TOOL_ENTRY",
                        "location": loc,
                        "message": "Tool entry must be a JSON object.",
                    }
                )
                continue
            tname = str(tool.get("name", "")).strip()
            if not tname:
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "MISSING_TOOL_NAME",
                        "location": loc,
                        "message": "Tool is missing required 'name' field.",
                    }
                )
            else:
                loc = f"tools[{tname}]"

            desc = str(tool.get("description", "")).strip()
            if not desc:
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "MISSING_TOOL_DESCRIPTION",
                        "location": loc,
                        "message": "Tool is missing required 'description' field.",
                    }
                )
            elif len(desc) < 12:
                findings.append(
                    {
                        "severity": "MEDIUM",
                        "rule": "VAGUE_TOOL_DESCRIPTION",
                        "location": loc,
                        "message": f"Tool description is too short ({len(desc)} chars); state purpose and constraints.",
                    }
                )

            schema = tool.get("inputSchema")
            if not isinstance(schema, dict):
                findings.append(
                    {
                        "severity": "HIGH",
                        "rule": "MISSING_INPUT_SCHEMA",
                        "location": loc,
                        "message": "Tool is missing JSON 'inputSchema' definition.",
                    }
                )
            else:
                if schema.get("type") == "object" and schema.get("additionalProperties") is not False:
                    findings.append(
                        {
                            "severity": "MEDIUM",
                            "rule": "OPEN_INPUT_SCHEMA",
                            "location": f"{loc}.inputSchema",
                            "message": "Set 'additionalProperties: false' on object inputSchema for strict validation.",
                        }
                    )

            perms = tool.get("permissions")
            if isinstance(perms, list):
                for perm in perms:
                    if BROAD_PERM_RE.search(str(perm).strip()):
                        findings.append(
                            {
                                "severity": "HIGH",
                                "rule": "OVERLY_BROAD_PERMISSION",
                                "location": f"{loc}.permissions",
                                "message": f"Overly broad tool permission '{perm}'.",
                            }
                        )

    if servers is None and tools is None:
        findings.append(
            {
                "severity": "HIGH",
                "rule": "UNRECOGNIZED_MCP_MANIFEST",
                "location": "$",
                "message": "JSON must contain at least 'mcpServers' or 'tools'.",
            }
        )

    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate MCP server configuration and tool manifest JSON files for missing "
            "descriptions, unpinned npx/uvx runners, hardcoded env secrets, and overly broad permissions."
        )
    )
    parser.add_argument(
        "manifest",
        help="Path to the MCP config or tool manifest JSON file.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on MEDIUM findings as well as HIGH findings.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    path = Path(args.manifest)

    if not path.is_file():
        msg = f"Manifest file not found: {path}"
        if args.json:
            print(json.dumps({"status": "FAIL", "error": msg, "findings": []}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Root of MCP manifest must be a JSON object.")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        if args.json:
            print(json.dumps({"status": "FAIL", "error": str(exc), "findings": []}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    findings = validate_manifest(data)
    high = sum(1 for f in findings if f["severity"] == "HIGH")
    med = sum(1 for f in findings if f["severity"] == "MEDIUM")
    failed = high > 0 or (args.strict and med > 0)

    report = {
        "status": "FAIL" if failed else "PASS",
        "manifest": str(path),
        "summary": {
            "high": high,
            "medium": med,
            "total_findings": len(findings),
        },
        "findings": findings,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"MCP Manifest Validation: {report['status']} (HIGH={high}, MEDIUM={med})")
        for f in findings:
            print(f"  [{f['severity']}][{f['rule']}] {f['location']} - {f['message']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
