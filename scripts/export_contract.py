"""Export actual official-SDK schemas, not hand-maintained schema guesses."""

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from youtube_mcp.contracts import SCHEMA_VERSION


async def main():
    with tempfile.TemporaryDirectory() as directory:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "youtube_mcp.server"],
            env={
                **os.environ,
                "YOUTUBE_MCP_LIVE": "0",
                "YOUTUBE_MCP_DB": str(Path(directory) / "schema.sqlite"),
            },
        )
        async with Client(params) as client:
            tools = await client.list_tools()
            resources = await client.list_resources()
            templates = await client.list_resource_templates()
            report = {
                "schema_version": SCHEMA_VERSION,
                "tools": tools.model_dump(mode="json"),
                "resources": resources.model_dump(mode="json"),
                "resource_templates": templates.model_dump(mode="json"),
            }
    Path("docs/mcp_contract.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print("Exported actual SDK tool/resource schemas to docs/mcp_contract.json")


if __name__ == "__main__":
    asyncio.run(main())
