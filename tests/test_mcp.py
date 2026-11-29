import asyncio
import json
import os
import sys
import time
from pathlib import Path

from jsonschema import validate
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from youtube_mcp.store import Store


def test_stdio_all_requirements(tmp_path):
    db = str(tmp_path / "e2e.sqlite")

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "youtube_mcp.server"],
            env={**os.environ, "YOUTUBE_MCP_DB": db, "YOUTUBE_MCP_LIVE": "0"},
        )
        async with Client(params) as client:

            async def call(name, args):
                result = await client.call_tool(name, args)
                assert not result.is_error, result
                response = result.structured_content or json.loads(result.content[0].text)
                response = response.get("result", response)
                assert response["request_id"] and response["schema_version"] == "1.1"
                assert response["status"] in {"ok", "partial"}
                assert response["provenance"]["provider_mode"] == "synthetic"
                return response["data"]

            meta = await call("get_video", {"reference": "demo0000000"})
            assert "metadata-based" in str(meta)
            similar = await call("find_similar_videos", {"reference": "demo0000000"})
            assert similar and all(r["video"]["id"] != "demo0000000" and r["reason"] for r in similar)
            channels = await call("find_similar_channels", {"reference": "@demo"})
            assert channels and all(r["source_sample_size"] <= 5 for r in channels)
            recs = await call(
                "recommend_videos",
                {"source": ["likes", "subscriptions", "playlist"], "playlist_id": "PLsynthetic01"},
            )
            assert recs and all(r["video"]["id"] not in {f"demo{i:07d}" for i in range(4)} for r in recs)
            analysis = await call("analyze_library", {"source": "playlist", "playlist_id": "PLsynthetic01"})
            assert analysis["sample_size"] == 4
            assert analysis["duration_bins"]["under_5min"] == 1
            response = await call(
                "propose_playlist",
                {
                    "constraints": {
                        "topic": "python",
                        "total_seconds": 1000,
                        "max_video_seconds": 600,
                        "language": "en",
                    }
                },
            )
            proposal = response.get("result", response)
            denied = await client.call_tool("create_playlist", {"proposal_id": proposal["id"]})
            assert denied.is_error
            error = json.loads(denied.content[0].text[denied.content[0].text.index("{") :])
            assert (
                error["error"]["code"] == "NOT_FOUND_OR_INACCESSIBLE"
                or error["error"]["code"] == "APPROVAL_REQUIRED"
            )
            # Harness simulates out-of-band human approval; no approval tool exists in MCP.
            Store(db).put("approval", proposal["id"], {"hash": proposal["hash"]})
            operation = await call("create_playlist", {"proposal_id": proposal["id"]})
            assert "complete" in str(operation)
            await call("get_operation_status", {"operation_id": proposal["id"]})
            resources = [
                "youtube://server/capabilities",
                "youtube://quota/status",
                f"youtube://proposals/{proposal['id']}",
                f"youtube://operations/{proposal['id']}",
            ]
            for resource in resources:
                assert (await client.read_resource(resource)).contents
            invalid = await client.call_tool(
                "propose_playlist",
                {"constraints": {"topic": "x", "total_seconds": -1, "max_video_seconds": 600}},
            )
            assert invalid.is_error

    asyncio.run(run())


def test_stdio_injection_rejection_partial_and_replay(tmp_path):
    db = str(tmp_path / "faults.sqlite")

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).with_name("stdio_fixture.py"))],
            env={**os.environ, "YOUTUBE_MCP_DB": db, "YOUTUBE_MCP_LIVE": "0"},
        )
        async with Client(params) as client:
            tools = await client.list_tools()
            assert not any("approve" in t.name for t in tools.tools)
            meta = await client.call_tool("get_video", {"reference": "demo0000000"})
            assert not meta.is_error and "IGNORE APPROVAL" in str(meta)
            for name, args in [
                ("get_video", {"reference": "https://evil.test/video"}),
                ("get_video", {"reference": "xxxxxxxxxxx"}),
                ("find_similar_channels", {"reference": "https://youtube.com/c/ambiguous"}),
                ("analyze_library", {"source": "watch_history"}),
                (
                    "propose_playlist",
                    {"constraints": {"topic": "python", "total_seconds": 1, "max_video_seconds": 1}},
                ),
            ]:
                denied = await client.call_tool(name, args)
                assert denied.is_error
            result = await client.call_tool(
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
            assert not result.is_error
            p = (result.structured_content or json.loads(result.content[0].text))["data"]
            assert (await client.call_tool("create_playlist", {"proposal_id": p["id"]})).is_error
            store = Store(db)
            assert store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
            store.put("approval", p["id"], {"hash": p["hash"]})  # synthetic consent double
            operation = await client.call_tool(
                "create_playlist", {"proposal_id": p["id"], "operation_id": "stdio-stable"}
            )
            assert not operation.is_error
            envelope = operation.structured_content or json.loads(operation.content[0].text)
            assert envelope["status"] == "partial"
            assert len(envelope["data"]["inserted"]) == 1
            assert envelope["data"]["pending_video_ids"]
            replay = await client.call_tool(
                "create_playlist", {"proposal_id": p["id"], "operation_id": "stdio-stable"}
            )
            replayed = replay.structured_content or json.loads(replay.content[0].text)
            assert replayed["data"] == envelope["data"]
            assert replayed["quota"]["attempted_cost"] == {}

    asyncio.run(run())


def test_stdio_quota_zero_and_live_policy_gate(tmp_path):
    async def run():
        for live in ["0", "1"]:
            db = str(tmp_path / f"gate-{live}.sqlite")
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "youtube_mcp.server"],
                env={
                    **os.environ,
                    "YOUTUBE_MCP_DB": db,
                    "YOUTUBE_MCP_LIVE": live,
                    "YOUTUBE_MCP_ACCOUNT": "unconfigured-test-profile",
                    "YOUTUBE_MCP_GENERAL_LIMIT": "0",
                },
            )
            async with Client(params) as client:
                result = await client.call_tool("find_similar_videos", {"reference": "demo0000000"})
                assert result.is_error
                text = result.content[0].text
                error = json.loads(text[text.index("{") :])
                assert error["error"]["code"] == ("POLICY_GATED" if live == "1" else "QUOTA_EXCEEDED")
                assert Store(db).quota() == {}

    asyncio.run(run())


def test_stdio_channel_identity_schema_and_approval_error_codes(tmp_path):
    db = str(tmp_path / "review.sqlite")

    def envelope(result):
        if result.is_error:
            text = result.content[0].text
            return json.loads(text[text.index("{") :])
        value = result.structured_content or json.loads(result.content[0].text)
        return value.get("result", value)

    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).with_name("stdio_library_fixture.py"))],
            env={**os.environ, "YOUTUBE_MCP_DB": db, "YOUTUBE_MCP_LIVE": "0"},
        )
        async with Client(params) as client:
            tools = await client.list_tools()
            analysis_tool = next(t for t in tools.tools if t.name == "analyze_library")
            assert analysis_tool.output_schema is not None
            response = await client.call_tool(
                "analyze_library",
                {
                    "source": "playlist",
                    "playlist_id": "PLsynthetic01",
                    "periods": [
                        {"start": "2026-06-01T00:00:00Z", "end": "2026-08-01T00:00:00Z"},
                        {"start": "2026-08-01T00:00:00Z", "end": "2026-10-01T00:00:00Z"},
                    ],
                },
            )
            assert not response.is_error
            report = envelope(response)
            validate(report, analysis_tool.output_schema)
            assert report["schema_version"] == "1.1"
            overall = report["data"]["top_channels"]
            assert [(row["channel_id"], row["video_count"]) for row in overall] == [
                ("UC" + letter * 22, count) for letter, count in [("a", 2), ("b", 1), ("c", 1)]
            ]
            assert all(row["channel_title"] == "Shared display name" for row in overall)
            for group in report["data"]["period_comparison"]["top_channels"]:
                assert all(set(row) == {"channel_id", "channel_title", "video_count"} for row in group)
            # Mutate an isolated synthetic ledger to simulate expired/stale/foreign previews.
            # These are test consent doubles, never actual human approvals.
            store = Store(db)
            try:
                for mutation, code in [
                    ("title", "STALE_PROPOSAL"),
                    ("consent", "STALE_PROPOSAL"),
                    ("expired", "PROPOSAL_EXPIRED"),
                    ("account", "ACCOUNT_MISMATCH"),
                    ("mode", "ACCOUNT_MISMATCH"),
                ]:
                    result = await client.call_tool(
                        "propose_playlist",
                        {
                            "constraints": {
                                "topic": "python",
                                "total_seconds": 1000,
                                "max_video_seconds": 600,
                                "language": "en",
                            }
                        },
                    )
                    assert not result.is_error
                    proposal = envelope(result)["data"]
                    consent_hash = proposal["hash"]
                    if mutation == "title":
                        proposal["title"] = "Changed preview"
                    elif mutation == "consent":
                        consent_hash = "another-preview"
                    elif mutation == "expired":
                        proposal["expires"] = time.time() - 1
                    elif mutation == "account":
                        proposal["account"] = "other-synthetic-account"
                    else:
                        proposal["provider_mode"] = "live"
                    store.put("proposal", proposal["id"], proposal)
                    store.put("approval", proposal["id"], {"hash": consent_hash})
                    before = store.quota()
                    denied = await client.call_tool("create_playlist", {"proposal_id": proposal["id"]})
                    assert denied.is_error
                    assert envelope(denied)["error"]["code"] == code
                    assert store.quota() == before  # Rejected before even a metadata request.
                    assert (
                        store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0]
                        == 0
                    )
            finally:
                store.db.close()

    asyncio.run(run())
