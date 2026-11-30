"""Repeatable synthetic stdio demo. Never creates or supplies human approval."""

import argparse
import asyncio
import json
import os
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from youtube_mcp.store import Store


async def demonstrate(db):
    calls = []
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "youtube_mcp.server"],
        env={**os.environ, "YOUTUBE_MCP_LIVE": "0", "YOUTUBE_MCP_DB": str(db)},
    )
    async with Client(params) as client:
        tools = await client.list_tools()

        async def call(name, arguments, expected_error=False):
            result = await client.call_tool(name, arguments)
            assert result.is_error == expected_error, result
            if result.is_error:
                text = result.content[0].text
                response = json.loads(text[text.index("{") :])
            else:
                response = result.structured_content or json.loads(result.content[0].text)
                response = response.get("result", response)
            calls.append(
                {"tool": name, "arguments": arguments, "expected_error": expected_error, "response": response}
            )
            return response

        metadata = await call("get_video", {"reference": "demo0000000"})
        assert "metadata-based" in metadata["data"]["summary_basis"]
        videos = await call("find_similar_videos", {"reference": "demo0000000", "limit": 5})
        channels = await call("find_similar_channels", {"reference": "@demo", "limit": 5})
        assert videos["data"] and channels["data"]
        recommendations = await call(
            "recommend_videos",
            {"source": ["likes", "subscriptions", "playlist"], "playlist_id": "PLsynthetic01"},
        )
        assert recommendations["data"]
        library = await call(
            "analyze_library",
            {"source": "playlist", "playlist_id": "PLsynthetic01", "split_at": "2026-07-01T00:00:00Z"},
        )
        assert library["data"]["sample_size"] == 4
        likes = await call("analyze_library", {"source": "likes", "split_at": "2026-07-01T00:00:00Z"})
        assert likes["data"]["period_comparison"]["status"] == "insufficient_history"
        proposal = (
            await call(
                "propose_playlist",
                {
                    "constraints": {
                        "topic": "python",
                        "total_seconds": 7200,
                        "max_video_seconds": 1200,
                        "language": "en",
                    }
                },
            )
        )["data"]
        assert proposal["total_seconds"] <= 7200
        assert all(v["duration_seconds"] <= 1200 and v["language"] == "en" for v in proposal["videos"])
        denied = await call("create_playlist", {"proposal_id": proposal["id"]}, expected_error=True)
        assert denied["error"]["code"] == "APPROVAL_REQUIRED"
        store = Store(str(db))
        assert (
            store.db.execute("SELECT count(*) FROM state WHERE kind IN ('approval','operation')").fetchone()[
                0
            ]
            == 0
        )
        store.db.close()
    return {
        "executed_at_utc": datetime.now(UTC).isoformat(),
        "kind": "official SDK stdio client demonstration",
        "mode": "synthetic",
        "status": "pass",
        "tools_discovered": [t.name for t in tools.tools],
        "human_review": "pending; this is AI engineering evidence",
        "approval": "none supplied",
        "account_writes": 0,
        "calls": calls,
        "summary": {
            "similar_videos": len(videos["data"]),
            "similar_channels": len(channels["data"]),
            "recommendations": len(recommendations["data"]),
            "library_sample_size": library["data"]["sample_size"],
            "proposed_videos": len(proposal["videos"]),
            "total_seconds": proposal["total_seconds"],
            "unused_seconds": proposal["shortfall_seconds"],
            "unapproved_creation": "correctly refused",
        },
        "limits": [
            "Not a conversational desktop-host demonstration or human stage review.",
            "Successful synthetic writes are covered separately by tests using explicit consent doubles.",
            "Temporary demo proposals cannot be approved later; make a new preview for a real human demonstration.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/mcp_demonstration.json"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        report = asyncio.run(demonstrate(Path(directory) / "demo.sqlite"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report["summary"], indent=2))
    print(f"Transcript: {args.output}. Human approval and live verification remain pending.")


if __name__ == "__main__":
    main()
