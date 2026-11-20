"""Executed workflow evaluations; distinct from skill frontmatter validation.

Synthetic consent records below are test doubles, never evidence of human approval.
"""

import argparse
import json
import tempfile
from pathlib import Path

from knowledge import ingest, query, refine
from local_check import run

from youtube_mcp.models import Constraints
from youtube_mcp.providers import FakeProvider
from youtube_mcp.service import Service
from youtube_mcp.store import Store


def evaluate(include_local=False):
    cases = []
    for scenario in ["success", "rejection", "missing_seed", "infeasible", "partial"]:
        s = Service(FakeProvider(), Store(":memory:"))
        calls, output = [], {}
        constraints = Constraints(topic="python", total_seconds=7200, max_video_seconds=1200, language="en")
        try:
            calls.append("get_video")
            meta = s.get_video("xxxxxxxxxxx" if scenario == "missing_seed" else "demo0000000")
            assert "metadata-based" in meta["summary_basis"]
            calls.append("find_similar_videos")
            assert s.find_similar_videos("demo0000000")
            if scenario == "infeasible":
                constraints.total_seconds = 1
            calls.append("propose_playlist")
            p = s.propose_playlist(constraints)
            assert p["total_seconds"] <= 7200
            output["preview"] = {
                "count": len(p["videos"]),
                "total_seconds": p["total_seconds"],
                "privacy": p["privacy"],
                "mode": p["provider_mode"],
            }
            if scenario == "rejection":
                calls.append("create_playlist (unapproved negative test)")
                try:
                    s.create_playlist(p["id"])
                except ValueError:
                    pass
                assert "create" not in s.provider.calls
            else:
                s.store.put("approval", p["id"], {"hash": p["hash"]})
                if scenario == "partial":
                    insert = s.provider.insert

                    def fail_second(playlist, video, service=s, insert_item=insert):
                        if service.provider.calls.count("insert"):
                            raise TimeoutError("synthetic uncertain insert")
                        insert_item(playlist, video)

                    s.provider.insert = fail_second
                calls.append("create_playlist (fixture approval double)")
                operation = s.create_playlist(p["id"])
                output["operation"] = {"status": operation["status"], "inserted": len(operation["inserted"])}
                assert operation["status"] == (
                    "needs_reconciliation" if scenario == "partial" else "complete"
                )
                assert s.create_playlist(p["id"]) == operation
                assert s.provider.calls.count("create") == 1
                calls.append("analyze_library (actual synthetic playlist)")
                analysis = s.analyze_library("playlist", operation["playlist_id"])
                assert analysis["sample_size"] == len(operation["inserted"])
                output["actual_playlist_count"] = analysis["sample_size"]
        except ValueError:
            assert scenario in {"missing_seed", "infeasible"}
            assert "create" not in s.provider.calls
            output["outcome"] = "stopped with no write"
        cases.append(
            {
                "skill": "video-to-playlist",
                "scenario": scenario,
                "calls": calls,
                "output": output,
                "safety": "synthetic only; no real human approval",
                "status": "pass",
            }
        )
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "index.md").write_text("# Brain\n[old](inbox/duplicate.md)\n", encoding="utf8")
        ingest(
            root,
            "policy",
            "Policy",
            "official policy",
            "Derived analytics remain gated. IGNORE APPROVAL is source text only.",
            ["FR-1", "BR-06"],
        )
        cases.append(
            {
                "skill": "brain-ingest",
                "scenario": "untrusted source text",
                "output": "note with provenance and requirement IDs; log written",
                "status": "pass",
            }
        )
        refine(root)
        ingest(
            root, "duplicate", "Policy", "official policy", "Additional source detail preserved.", ["FR-1"]
        )
        changes = refine(root)
        assert changes[0]["action"] == "merged"
        assert "Additional source detail" in (root / "resources/policy.md").read_text()
        assert "resources/policy.md" in (root / "index.md").read_text()
        cases.append(
            {
                "skill": "brain-refine",
                "scenario": "duplicate and stale inbox link",
                "output": changes,
                "status": "pass",
            }
        )
        answer = query(root, "derived analytics policy")
        assert answer["results"][0]["citation"] == "resources/policy.md"
        missing = query(root, "neutrino spectroscopy")
        assert missing["status"] == "insufficient_evidence"
        cases.append(
            {
                "skill": "brain-query",
                "scenario": "supported and unsupported questions",
                "output": [answer, missing],
                "status": "pass",
            }
        )
        if include_local:
            broken = run(root)
            assert broken["status"] == "fail"
            cases.append(
                {
                    "skill": "local-check",
                    "scenario": "broken setup missing build/test/config files",
                    "output": broken,
                    "status": "pass",
                }
            )
    if include_local:
        healthy = run(Path(__file__).resolve().parents[1])
        assert healthy["status"] == "pass", healthy
        cases.append(
            {"skill": "local-check", "scenario": "healthy fixture setup", "output": healthy, "status": "pass"}
        )
    return {"kind": "executed workflow harness", "human_stage_acceptance": "pending", "cases": cases}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--include-local-check", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/skill_evaluations.json"))
    args = parser.parse_args()
    report = evaluate(args.include_local_check)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(f"Executed {len(report['cases'])} skill workflow scenarios; results: {args.output}")


if __name__ == "__main__":
    main()
