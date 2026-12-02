# Mega Knight YouTube Video Intelligence MCP

A local Python MCP server for finding related educational videos, comparing channels, making recommendations, analyzing available library metadata and preparing constrained playlists. The AI client handles the conversation; the server checks the rules and controls provider access.

**Current scope:** all five workflows exist in synthetic fixture mode. An official YouTube Data API adapter is implemented and mock tested. Live derived features and all live playlist commits remain gated. The supplied SRS is not satisfied as a complete live release merely because fixture tests pass.

Start with [run on this laptop](docs/run_on_this_laptop.md), [project status](PROJECT_STATUS.md), [viva guide](docs/viva_guide.md) and [team](docs/team.md).

## Quick start on Windows

From this folder, with Python 3.12+ and package-download access:

```powershell
.\scripts\setup.ps1
.\.venv\Scripts\python.exe scripts/local_check.py --output tmp/local-check.json
.\.venv\Scripts\python.exe scripts/run_validation.py
```

The setup helper uses the existing lockfile and generates `tmp/client/codex_mcp.toml` and `tmp/client/mcp_config.json`. Merge the appropriate snippet into the chosen client's existing MCP configuration and reload it. It does not install a connection automatically. This server uses stdio; running it directly does not open a chat interface.

The laptop installation and [complete local validation](docs/local_verification_20261121.md) now pass: **155 tests, 97.29% line coverage**, all nine engineering checks, the scripted MCP demo and ten skill scenarios. Run MCP/asyncio checks in ordinary PowerShell; this restricted coding session blocks Windows event-loop startup. The merged baseline separately passed [hosted CI](https://github.com/Varun576253/youtube-video-intelligence-mcp/actions/runs/44899467257): 139 tests and 97.39% line coverage. New local changes have not run in hosted CI.

## Tools and resources

| Tool | Purpose |
|---|---|
| get_video | Metadata and an explicitly metadata-based summary |
| find_similar_videos | Explainable local TF-IDF cosine ranking |
| find_similar_channels | Channel ranking from bounded metadata samples |
| recommend_videos | Recommendations from selected library sources |
| analyze_library | Channel/category/duration counts and qualified date comparisons |
| propose_playlist | Fixed preview with strict constraints, hash and expiry |
| create_playlist | Execute only an exact human-approved proposal |
| get_operation_status | Read saved progress without replaying writes |

Read-only resource URI forms: `youtube://server/capabilities`, `youtube://quota/status`, `youtube://proposals/{proposal_id}`, `youtube://operations/{operation_id}`.

Fixture references: video `demo0000000`, channel `@demo`, playlist `PLsynthetic01`. There is no watch history or transcript download. Video metadata is untrusted data. Selection is greedy by relevance; it does not guarantee optimal time fill.

## Demonstrate

```powershell
.\.venv\Scripts\python.exe scripts/demonstrate_mcp.py --output tmp/mcp-demo.json
.\.venv\Scripts\python.exe scripts/evaluate_skills.py --include-local-check --output tmp/skills.json
```

The scripted demo verifies discovery, recommendations, analysis, a strict English Python playlist preview and refusal of unapproved creation. It supplies no approval and performs no account write. Use the [conversational runbook](docs/run_on_this_laptop.md) for the actual viva client. A human approval demonstration remains a separate task.

## Engineering and documentation

- [Supplied SRS v1.3](docs/software_requirements.md) and [acceptance-test mapping](docs/srs_alignment.md).
- [Architecture and diagrams](docs/architecture.md), [development plan](docs/full_development_plan.md), [ADRs](docs/adr/005.md).
- [API and error contracts](docs/api.md), [exported SDK schemas](docs/mcp_contract.json), [operations and recovery](docs/operations.md).
- [Completion matrix](docs/completion_matrix.md), [traceability](docs/traceability.md), [validation](docs/validation.md), [defects](docs/defects.md).
- [Second Brain](brain/index.md), [product skill](skills/video-to-playlist/SKILL.md) and the other four skills.
- [Current local follow-up](docs/followup_20261121.md), [human review handoff](docs/review_handoff.md), [live release prerequisites](docs/live_release_handoff.md).

The source documents supplied for this continuation are preserved unchanged under `inputs/`. Earlier README and status statements are retained as historical snapshots. This local directory was retrieved as a text source snapshot because cloning was unavailable; it has no Git history. The authorized follow-up is published in [draft PR #24](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/24) on `codex/megaknight-local-verification`, with the existing remote history and original binaries preserved. No merge or release is authorized.

