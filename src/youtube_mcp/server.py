from __future__ import annotations

import json
import logging
import os
import sys
from typing import Annotated, Literal

from mcp.server import MCPServer
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from .contracts import SCHEMA_VERSION, AnalysisResponse
from .models import Constraints
from .providers import LiveProvider
from .responses import domain_response
from .service import Service

service = Service(
    provider=LiveProvider(os.environ["YOUTUBE_MCP_ACCOUNT"]) if os.getenv("YOUTUBE_MCP_LIVE") == "1" else None
)
mcp = MCPServer("YouTube Lab MCP")

Reference = Annotated[str, Field(min_length=1, max_length=1000)]
Identifier = Annotated[str, Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")]
Limit = Annotated[int, Field(ge=1, le=20, strict=True)]
Source = Literal["likes", "subscriptions", "playlist"]


def main():
    logging.basicConfig(level=logging.WARNING, format="%(message)s", stream=sys.stderr, force=True)
    logging.getLogger("youtube_mcp.audit").setLevel(logging.INFO)
    mcp.run()


if __name__ == "__main__":
    main()
