# MCP Server Patterns (Python FastMCP & TypeScript)

Reference templates for least-privilege, transport-safe MCP servers.

## 1. Python `FastMCP` Minimal Server (stdio)

```python
import logging
import sys
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# Always log to stderr on stdio MCP servers so stdout stays valid JSON-RPC
logging.basicConfig(stream=sys.stderr, level=logging.INFO)

WORKSPACE_ROOT = Path.cwd().resolve()
mcp = FastMCP("workspace-docs")


@mcp.tool()
def read_doc_summary(relative_path: str, max_lines: int = 40) -> str:
    """Read the first N lines of a markdown file strictly inside the workspace root."""
    if not (1 <= max_lines <= 200):
        raise ValueError("max_lines must be between 1 and 200.")
    target = (WORKSPACE_ROOT / relative_path).resolve()
    target.relative_to(WORKSPACE_ROOT)  # Raises ValueError if path escapes root
    if target.suffix.lower() != ".md" or not target.is_file():
        raise ValueError("Target must be an existing .md file inside the workspace.")
    lines = target.read_text(encoding="utf-8").splitlines()[:max_lines]
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

## 2. TypeScript MCP SDK Minimal Server (stdio)

```ts
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer({ name: "status-tools", version: "1.0.0" });

server.tool(
  "get_service_status",
  "Return health metadata for an allowlisted internal service.",
  { service: z.enum(["api", "worker", "billing"]) },
  async ({ service }) => ({
    content: [{ type: "text", text: JSON.stringify({ service, status: "ok" }) }],
  })
);

const transport = new StdioServerTransport();
await server.connect(transport);
```

## 3. Pinned MCP Client Config Example (`mcp.json`)

```json
{
  "mcpServers": {
    "docs": {
      "command": "npx",
      "args": ["-y", "@example/docs-mcp@1.4.2", "--root", "./docs"],
      "permissions": ["read:docs"]
    }
  }
}
```

## 4. Transport & Security Checklist

- [ ] Stdio servers emit **zero** non-JSON-RPC bytes to `stdout`.
- [ ] Streamable HTTP servers validate `Origin`, authenticate callers, and bind `127.0.0.1` for local-only use.
- [ ] Every tool defines a concise `description` and strict typed schema (`additionalProperties: false`).
- [ ] File/URL arguments are validated against explicit allowlists or workspace roots.
- [ ] Package runner commands (`npx`, `uvx`) are pinned to exact versions.
