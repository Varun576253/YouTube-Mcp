# MCP API contract 1.1

The server uses the official `mcp==2.3.0` Python SDK, `MCPServer`, and stdio. The tested client is that SDK's `Client` on Python 3.12.14 / Windows 11. A desktop conversational host has not yet been demonstrated. [Exported schemas](mcp_contract.json) come from actual `list_tools`, `list_resources` and `list_resource_templates`; regenerate with `python scripts/export_contract.py`.

| Tool | Arguments | Data result |
|---|---|---|
| get_video | reference: supported HTTPS watch/short/Shorts URL or 11-character ID | Metadata, URL, metadata excerpt, fetched/expiry timestamps, cache indication |
| find_similar_videos | reference, limit 1..20 (default 10) | Ranked videos, scores, shared terms, ranking reason |
| find_similar_channels | canonical channel ID, @handle or URL; limit 1..20 | Channel URL, source sample size, candidate sample size, mean relevance, evidence warning |
| recommend_videos | source: likes/subscriptions/playlist or up to three distinct sources; playlist_id for playlist; limit; include_known=false | Equal-source-weighted scores, signal provenance, source coverage |
| analyze_library | source, playlist_id, split_at, time_basis, periods | Deduplicated counts, channels/categories, duration bins/mean/median, date-qualified trends/comparisons |
| propose_playlist | constraints, title (1..150 characters) | Frozen ordered proposal, hash, account/mode, private visibility, expiry, total, shortfall, constraint report |
| create_playlist | proposal_id, optional stable operation_id | Durable complete/needs_reconciliation operation; known inserted/pending/uncertain IDs |
| get_operation_status | operation_id | Owned durable operation; never resumes mutations |

All successful tool results have `schema_version`, `request_id`, `status`, `data`, `warnings`, `provenance`, `quota`. The SDK may place this in structured content or JSON text content; support both. `quota.attempted_cost` counts dispatched requests for this call, not held reservations. A partial write returns `status=partial` and `data.status=needs_reconciliation`; inspect pending and uncertain items. Errors use MCP `is_error=true` with the same JSON envelope and `error.code/message`. The SDK prefixes error text with its tool context; parse from the first `{`. Schema rejection by the SDK happens before the domain envelope and uses the SDK's validation error format.

Version 1.1 changes the analysis channel-count shape; clients must migrate from the old overall name/count tuples and period ID/count tuples. `analyze_library` now publishes a typed SDK output schema, including `ChannelCount`, in [mcp_contract.json](mcp_contract.json). This local schema revision does not enable any live feature or constitute a release.

### Channel identity and counts

Overall `data.top_channels` is a list of records:

```json
{"channel_id":"UCaaaaaaaaaaaaaaaaaaaaaa","channel_title":"Shared display name","video_count":2}
```

The count is the number of distinct analyzed video IDs belonging to that channel ID. Separate channel IDs remain separate even when their titles are identical. A title is display metadata, never an aggregation key. Lists sort by descending video_count, then ascending channel_id. If the same ID has conflicting sampled titles, use the lexicographically smallest nonempty title (Unicode code-point order) across the analyzed sample; an entirely missing title remains the empty string. This deterministic label is not a claim of newest channel metadata.

`data.period_comparison.top_channels` is always two lists of the same record shape when a comparison is requested. For explicit intervals they follow interval order; for split_at they are before/on-or-after. Both lists use the same display-title selection as the overall sample. Empty periods return empty lists, and insufficient dated history returns `[[], []]` with the existing insufficient_history status. No new dates or history are inferred.

Application codes: INVALID_INPUT, NOT_FOUND_OR_INACCESSIBLE, AUTH_REQUIRED, INSUFFICIENT_SCOPE, QUOTA_EXCEEDED, RATE_LIMITED, CHANNEL_REQUIRED (youtubeSignupRequired), CONSTRAINT_UNSATISFIED, APPROVAL_REQUIRED, PROPOSAL_EXPIRED, ACCOUNT_MISMATCH, STALE_PROPOSAL, POLICY_GATED, TIMEOUT, PROVIDER_FAILURE, INTERNAL_ERROR. Ambiguous provider write errors become a durable reconciliation operation. No provider response body is returned.

Approval failures use explicit domain codes independent of exception/recovery wording, including rechecks within the atomic operation claim:

| Condition | Code |
|---|---|
| Proposal expiry reached | PROPOSAL_EXPIRED |
| Proposal content/hash, consent hash, or approved video metadata changed | STALE_PROPOSAL |
| Record/explicit consent account or provider mode differs from the operation owner | ACCOUNT_MISMATCH |
| Consent missing, rejected or already consumed | APPROVAL_REQUIRED |

These conditions block writes. Ownership checks do not reveal foreign records. A known operation ID still returns its owned durable state before preview-expiry or consumed-consent checks, without replaying provider calls. Correct error classification is not a bypass of one-use consent, digest, expiry or metadata revalidation.

Resources: `youtube://server/capabilities`, `youtube://quota/status`, `youtube://proposals/{proposal_id}`, `youtube://operations/{operation_id}`. Proposal/operation resources enforce both account and provider mode. Resources contain JSON text. Proposal metadata remains untrusted and cannot authorize writes. No approval tool or write-capable resource exists.

Constraints accept topic or seed_reference, total_seconds (1..86400), max_video_seconds (1..86400), optional lower-case language code, max_items (1..20), and min_total_seconds (0..86400). Integers are strict and extra fields are refused. A language requirement matches the declared primary language in live mode and excludes unknown values. Live and upcoming videos and videos with unknown duration cannot enter a proposal. An unmet minimum fill rejects the proposal. Playlists are private.

Live previews include watch URLs and the verified destination channel. The account owner uses the trusted CLI to approve and save the exact preview. The proposal ID is also the live operation ID. Use `get_operation_status` to retrieve the resulting `playlist_url` and check whether YouTube confirmed the approved contents and order.

Time basis is `playlist_added` (default), `published` (explicit publication metadata, never like/watch time), or `snapshot` (insufficient history without observations). `split_at` must include a timezone. Alternatively give exactly two ordered, nonoverlapping periods, each with timezone-aware `start` and `end`; intervals are `[start,end)`. Monthly trends use UTC. A zero baseline returns null percentage and an absolute change. Counts describe the bounded observed sample; subscriptions are counted as channels separately from sampled upload videos. No like timestamp or watch history exists.

The Provider protocol isolates videos/search/channel/uploads/library/create/insert. LiveProvider owns all raw Google JSON, scopes, endpoints, pagination and transport. Search is at most two pages and 100 hydrated candidates, likes and supplied playlists at most 100 items, subscriptions at most 20 channel feeds with at most five uploads each. Coverage reports fetched pages, truncation and available excluded-record counts. Missing evidence stays null. No remote data is used in ordinary CI.

See [security and operations](operations.md), [decisions/deviations](deviations.md), and [completion matrix](completion_matrix.md).
