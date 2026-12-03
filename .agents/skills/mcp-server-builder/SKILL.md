---
name: mcp-server-builder
description: Scaffolds and validates Model Context Protocol (MCP) servers in Python (FastMCP) and TypeScript with least-privilege tool schemas, strict input validation, pinned runtime commands, and stdio or Streamable HTTP transport. Don't use for general REST/GraphQL APIs (use enterprise-backend-api instead).
---

# MCP Server Builder

Use this skill when building, reviewing, or packaging Model Context Protocol (MCP) servers for Antigravity, Claude Code, Codex, or other MCP-compatible hosts.

## Design Standards

1. **Transport Selection**:
   - Use **stdio** (`mcp.run()` / `StdioServerTransport`) for local CLI/workspace tools. Never write debug logs to `stdout` on stdio servers—send all logs to `stderr`.
   - Use **Streamable HTTP** for remote/shared team servers with OAuth2/bearer auth, explicit `Origin` checks, and request timeouts.
2. **Least-Privilege Tool Schemas**:
   - Give every tool a concise, unambiguous `description`, a typed JSON `inputSchema` (`additionalProperties: false`), and read-only annotations when it does not mutate state.
   - Keep tools narrow and composable; never expose a generic "run arbitrary shell command" or unrestricted `/` filesystem tool.
3. **Strict Input Validation & Bounded Output**:
   - Validate paths against an explicit workspace root, constrain enums/limits, and truncate large responses so tools never overflow the host agent's context window.
4. **Pinned Supply Chain**:
   - Pin package versions in MCP client configs (`npx -y @scope/pkg@1.2.3`, `uvx pkg==1.2.3`)—never ship unpinned or `@latest` runners.
   - Never hardcode API tokens or credentials in `mcpServers.*.env` manifest files; reference secret managers or runtime environment injection.

See Python (`FastMCP`) and TypeScript templates in [references/mcp-patterns.md](references/mcp-patterns.md).

## Automated Manifest & Tool Schema Validation

Run the bundled stdlib Python validator against any MCP server config or tool-manifest JSON file:

```bash
python3 .agents/skills/mcp-server-builder/scripts/validate_mcp_manifest.py /path/to/mcp.json
python3 .agents/skills/mcp-server-builder/scripts/validate_mcp_manifest.py /path/to/mcp.json --json
```

Run `--help` to view all options (`--json`, `--strict`). Fix all `HIGH` findings (unpinned `npx`/`uvx`, wildcard permissions, missing descriptions, hardcoded env secrets) before publishing.
