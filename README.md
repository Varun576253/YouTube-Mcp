# Mega Knight YouTube Video Intelligence MCP

A local Python MCP server for finding related educational videos, comparing channels, making recommendations, analyzing available library metadata and preparing constrained playlists. The AI client handles the conversation; the server checks the rules and controls provider access.

**Current scope:** all five workflows exist in synthetic fixture mode. Live playlist previews fetch real YouTube videos, and the account owner can save the exact private playlist in the trusted approval terminal. Live similarity scoring and derived library workflows remain gated. See the [live playlist setup](docs/run_on_this_laptop.md#human-approval-and-live-work).

Start with [run on this laptop](docs/run_on_this_laptop.md), [project status](PROJECT_STATUS.md), [viva guide](docs/viva_guide.md) and [team](docs/team.md).

## Course submissions

Use the [current YouTube-Mcp repository](https://github.com/Varun576253/YouTube-Mcp) for both submissions. The [work-item index](docs/work_items.md) identifies the repository that holds the earlier issues and review history.

- **Submission 2 (Design)** — [Architecture and UML](docs/architecture.md), [ADRs](docs/adr), [brain-refine](skills/brain/brain-refine/SKILL.md), [brain-query](skills/brain/brain-query/SKILL.md), [local-check](skills/local-check/SKILL.md), and the [Stage 2 vault review](brain/projects/youtube-mcp/stage-2-design-review.md).
- **Submission 3 (Testing)** — [Automated tests](tests), [test plan and results](docs/testing.md), [product skill](skills/video-to-playlist/SKILL.md), [defect log](docs/defects.md), [traceability](docs/traceability.md), and the [Stage 3 vault review](brain/projects/youtube-mcp/stage-3-testing-review.md).

## Quick start on Windows

From this folder, with Python 3.12+ and package-download access:

```powershell
.\scripts\setup.ps1
.\.venv\Scripts\python.exe scripts/local_check.py --output tmp/local-check.json
.\.venv\Scripts\python.exe scripts/run_validation.py
```

The setup helper uses the existing lockfile and generates `tmp/client/codex_mcp.toml` and `tmp/client/mcp_config.json`. Merge the appropriate snippet into the chosen client's existing MCP configuration and reload it. It does not install a connection automatically. This server uses stdio; running it directly does not open a chat interface.

The 7 December submission passed **158 local tests**, the coverage gates, and **10 skill scenarios**. GitHub Actions also passed for submission commit `69e8ac0`. Run local MCP checks in ordinary PowerShell. [Testing report](docs/testing.md) · [Submission Actions run](https://github.com/Varun576253/YouTube-Mcp/actions/runs/47880803012)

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
- [November follow-up](docs/followup_20261121.md), [human review handoff](docs/review_handoff.md), [provider clarification draft](docs/live_release_handoff.md).

The original project documents are preserved unchanged under [inputs](inputs). [README history](README_HISTORY.md) and [project status history](PROJECT_STATUS_HISTORY.md) preserve the earlier snapshot and its evidence.

