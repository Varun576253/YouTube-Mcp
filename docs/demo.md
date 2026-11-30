# Demonstration runbook

All following product examples default to deterministic synthetic fixtures. They do not demonstrate live OAuth or writes. Tool responses use the [API envelope](api.md).

1. Run `python scripts/local_check.py --output docs/evidence/local_check.json`. Show each build/lint/test/knowledge result and actual MCP server-start/fetch result.
2. Connect the MCP host using [setup](operations.md). Read youtube://server/capabilities and youtube://quota/status. Confirm mode=synthetic.
3. Call get_video with reference=demo0000000. Explain that the excerpt is from metadata, without transcript access. Call find_similar_videos with that reference; inspect score, shared_terms, URLs and stable ID ties.
4. Call find_similar_channels with @demo, then its canonical ID. Inspect sample sizes and sampling limits. An ambiguous /c/name URL is rejected.
5. Call recommend_videos with source=[likes,subscriptions,playlist] and playlist_id=PLsynthetic01. Show equal source weights and exclusion of already-known videos.
6. Call analyze_library with source=playlist, playlist_id=PLsynthetic01 and split_at=2026-07-01T00:00:00Z. Four distinct fixture videos have one addition before the split and three on/after. Demonstrate likes returning insufficient date history. Use explicit published basis only to describe publication, never engagement timing.
7. Call propose_playlist with constraints={topic:python,total_seconds:7200,max_video_seconds:1200,language:en}. Inspect every item, total, shortfall, private visibility, account/mode, hash and expiry. A one-second budget is infeasible. Calling create_playlist before approval fails with zero writes.
8. Stop for the human to independently review and approve or reject in the isolated terminal described in operations.md. The agent must not run this action. Rejection ends the workflow. If the human approves, call create_playlist with proposal_id and a stable operation_id, then get_operation_status. The reference is synthetic:// rather than a fabricated live YouTube URL. Analyze the returned synthetic playlist ID in the same running server.
9. For reproducible fault/replay evidence without human/account actions, run `python -m pytest tests/test_mcp.py -q`: actual stdio covers all five FRs, invalid/private seeds, untrusted metadata, partial insert, replay, quota rejection and live gating. Consent in these tests is an explicitly labelled synthetic test double.
10. Run `python scripts/evaluate_skills.py --include-local-check`. Inspect the machine-readable transcript, including healthy/broken setup and supported/unsupported knowledge questions. Run `python scripts/knowledge.py query --question "derived policy permission"` and cite notes 04/13; no provider clearance exists.
11. Walk FR-5 through [traceability](traceability.md), its actual GitHub issue and PR #22, ADR 002, service/store code, regression tests, video-to-playlist skill and note 07. Show [stage reviews](stage_reviews.md), which have no fabricated human sign-off.

## Recorded non-approving demo

Run `python scripts/demonstrate_mcp.py` to save a complete stdio transcript through discovery, analysis, constrained preview and refusal of unapproved creation. This command never records consent or performs an account write. Its temporary proposal is not retained for later approval. See [human review handoff](review_handoff.md) and [actual transcript](evidence/mcp_demonstration.json).
