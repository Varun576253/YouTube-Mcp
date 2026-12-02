Historical snapshot from main before the 21 November local follow-up. For current status, read PROJECT_STATUS.md.

# YouTube Lab MCP

Start here for progress and next actions: [Project status and remaining work](PROJECT_STATUS.md).

YouTube Video Intelligence MCP Server implementing the five required workflows with deterministic synthetic fixtures and an official API adapter. Default mode uses deterministic synthetic videos and makes no YouTube calls. Python 3.12+ and the official MCP SDK v2 are required.

## Quick start (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\youtube-mcp.exe
```

Server uses stdio: connect from an MCP host rather than expecting a terminal chat UI. Example host configuration (replace absolute executable path):

```json
{"mcpServers":{"youtube-lab":{"command":"C:/absolute/project/.venv/Scripts/python.exe","args":["-m","youtube_mcp.server"]}}}
```

Tools: `get_video`, `find_similar_videos`, `find_similar_channels`, `recommend_videos`, `analyze_library`, `propose_playlist`, `create_playlist`, `get_operation_status`. Resource URIs: `youtube://server/capabilities`, `youtube://quota/status`, `youtube://proposals/{proposal_id}`, `youtube://operations/{operation_id}`. Try video ID `demo0000000`, channel `@demo`, playlist `PLsynthetic01`. Sources are likes/subscriptions/playlist, individually or as a list of up to three distinct sources; combined libraries deduplicate IDs and expose provenance/coverage. No watch history is available.

`propose_playlist` accepts structured constraints such as `{"topic":"python","total_seconds":1000,"max_video_seconds":600,"language":"en","max_items":20}`. AI host interprets natural language; Pydantic enforces schema. Total is an upper bound and preview shows shortfall. Unknown or nonexact language is excluded in strict mode.

Human must review preview in a separate trusted terminal, then run:

```powershell
.\.venv\Scripts\youtube-approve.exe approve PROPOSAL_ID
```

The CLI displays all items/account/privacy/expiry and requires typing the full hash. It rejects redirected input. No MCP confirmation boolean or approval tool exists. The host must prevent autonomous agents from running this CLI or editing its state; unrestricted filesystem/shell access defeats local trust separation. After human approval the host may call `create_playlist`; it reserves commit quota and revalidates metadata/access, rejecting changed previews before any write. Partial/ambiguous failures are recorded; repeated calls return ledger status and never repeat mutations. Manual account reconciliation is required after uncertainty. Creation is private.

## Live adapter and limitations

The official API read/OAuth/private-write adapter exists but was tested only against HTTP mocks. LIVE similarity, analytics, recommendation, proposals and all account commits are blocked pending resolution of the developer-policy derived-metrics conflict. Basic `get_video` can be enabled using `YOUTUBE_MCP_LIVE=1` and `YOUTUBE_MCP_ACCOUNT` after local `youtube-approve auth --account ALIAS --client-secrets C:/outside/repo/client.json`; writes additionally need `--write`. OS keyring stores tokens. The trusted auth CLI verifies the authenticated channel and stores its binding in the OS vault. Live commits remain hard-gated; deployed account operations must verify that binding. External OAuth Testing can expire refresh tokens after seven days. Do not put secrets in this repository.

No persistent library cache is enabled. Metadata get_video responses have a profile/mode-scoped 24-hour cache with fetched/expiry timestamps and zero extra quota on a hit. Preview metadata is swept after its 15min expiry plus at most 24h on next startup/access; dormant local files require the user's deletion/scheduled lifecycle controls. This is a local baseline, not a production retention service. `youtube-approve delete-data --account ALIAS` deletes local state and selected token. Minimal operation IDs/status remain until explicit deletion. DB defaults to `~/.youtube-mcp/state.sqlite`; set `YOUTUBE_MCP_DB` for isolation. Keep this directory under user-only OS access.

Quota is atomically reserved for the complete bounded workflow before any provider call. Every dispatched API request charges the reservation; unused capacity is released on success or failure. Failed/ambiguous dispatched requests remain charged. Preview preflights potential writes but releases unused write capacity; commit independently reserves validation plus all writes before fetching metadata. Persistent accounting resets by Pacific calendar day. Reservations expire after ten minutes following a crashed process. No API retries occur. Configure `YOUTUBE_MCP_SEARCH_LIMIT`, `YOUTUBE_MCP_GENERAL_LIMIT`, `YOUTUBE_MCP_COST_VERSION`, and JSON `YOUTUBE_MCP_COST_MAP` with `read_unit`, `search_call`, `write_unit` (positive integers; defaults 1/1/50). Conservative reservation scaling accommodates changed costs. This local tracker cannot account for API consumption by other apps: set allocations below the project quota.

Reads bound to 100 candidates per source, subscriptions to 20 channels with five upload samples each, playlists to 20 items. Similarity uses up to 100 candidates total. Read workflows have a 30s deadline and write workflows 60s, checked before dispatch; each request uses remaining time, bounded to 30s. An in-flight transport timeout can leave a write ambiguous and is recorded without retry. No persistent library cache is enabled; the 24h TTL applies to metadata cache and preview-retention sweep. Unknown durations remain visible in analysis and are excluded from proposals; active/upcoming streams are excluded. There is no transcript download or semantic AI summary: summaries explicitly use metadata.

## Development evidence

[SRS target requirements](docs/software_requirements.md), [formal development plan](docs/full_development_plan.md), [implementation plan](docs/development_plan.md), [traceability](docs/traceability.md), [brain](brain/index.md), [skills](skills/video-to-playlist/SKILL.md), [live-check gate](docs/live_checks.md). CI builds/lints/tests, validates knowledge links and scans secrets; configure repository branch protection for required human review. Real team members, GitHub issues/PRs, production deployment, OAuth verification, provisioned live runner/job execution and policy clearance remain to be assigned/completed. No remote repository or account write was created by this work.

```powershell
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe -m ruff check src tests scripts
.\.venv\Scripts\python.exe -m ruff format --check src tests scripts
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/validate_repository.py
```

Official references: [SDK](https://github.com/modelcontextprotocol/python-sdk), [Data API](https://developers.google.com/youtube/v3/docs), [quota](https://developers.google.com/youtube/v3/determine_quota_cost), [policies](https://developers.google.com/youtube/terms/developer-policies), [OAuth](https://developers.google.com/identity/protocols/oauth2).

## Current delivery and evidence (2026-11-09)

[Initial requirement gap checklist](docs/gap_checklist.md), [updated completion matrix](docs/completion_matrix.md), [API and exported schemas](docs/api.md), [setup/privacy/recovery](docs/operations.md), [demonstration](docs/demo.md), [defects and regressions](docs/defects.md), [stage-review evidence](docs/stage_reviews.md), [deviations and blockers](docs/deviations.md), [validation record](docs/validation.md).

All current MCP domain responses use a 1.1 envelope with data, request ID, warnings, provenance/coverage and attempted quota. Analysis channel counts use stable channel IDs with separate display titles and video counts, consistently overall and per period; clients must migrate from the earlier tuple shapes. Approval expiry, stale content and account/mode mismatch have distinct explicit error codes. See [API migration details](docs/api.md). The official SDK can deliver responses as structured content or JSON text. Recommend accepts include_known; analysis supports explicit publication or playlist-addition time, two half-open periods and UTC monthly trends; missing snapshots return insufficient_history. Constraints accept a topic or seed_reference and optional explicit min_total_seconds. Playlist writes consume approval atomically, accept an optional stable operation_id and never replay uncertain mutations.

Run executed skill workflows with `python scripts/evaluate_skills.py --include-local-check`. This is a behavioral harness with synthetic approval doubles, not human stage acceptance. Knowledge operations are also usable through `python scripts/knowledge.py`. The [live-read workflow](.github/workflows/live-read.yml) is separate, disabled until provisioned, read-only, and limited to five general units per Pacific day with zero searches. Live derived features and account commits are not completed or compliant merely because local tests pass.


GitHub delivery: [implementation PR #22](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/22), [passing hosted CI](https://github.com/Varun576253/youtube-video-intelligence-mcp/actions/runs/42517272930), [real issue/PR map](docs/remote_links.json). The implementation is on `codex/complete-youtube-mcp`; `main` remains the bootstrap until independent human review. Earlier statements that no remote repository existed describe the local-only phase. No live YouTube writes, human approvals or release tag are claimed.

The local Codex connection `youtube-intelligence-synthetic` is installed and enabled in fixture mode; reload MCP tools to use it in an existing client. [Installed connection details](docs/operations.md#installed-codex-connection).

Follow-up engineering evidence: [full stdio demonstration](docs/evidence/mcp_demonstration.json), [human review handoff](docs/review_handoff.md), and [live-release decision packet](docs/live_release_handoff.md). DEF-14 fixes existing POSIX directory permission changes; the expanded suite has 114 passing tests on Windows and Linux. Human sign-off remains pending.
