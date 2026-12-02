# YouTube MCP development plan

Status: executable baseline plan, 8 November 2026. Academic team names and dates remain to be assigned; no contributions or GitHub activity are claimed.

## Scope and architecture
Python 3.12+, official MCP Python SDK v2/MCPServer over stdio, Pydantic validation, SQLite proposal/operation ledger, provider interface with deterministic synthetic FakeProvider and opt-in official YouTube Data API v3 adapter. AI clients translate natural language into validated arguments. No scraping, watch history, or invented caption access. Metadata summaries explicitly identify their fallback. Similarity uses explainable TF-IDF cosine and channel aggregate relevance.

FR-1 video similarity; FR-2 channel similarity; FR-3 recommendations from authorized likes, subscriptions and supplied playlists; FR-4 library category/channel/duration and actual timestamp period analytics; FR-5 constrained playlist preview and separately human-approved creation. Strict maximum length, total <= budget, unknown strict language excluded, duration shortfall disclosed. Local CLI approves frozen account-bound expiring hashes; tools cannot authorize themselves. Default private playlists; ambiguous writes stop without retries and are recorded.

LIVE derived analytics/similarity are gated pending documented resolution of YouTube developer policy III.E.4.h. Synthetic fixture algorithms remain available. API metadata cache has 24h TTL; no credentials in source, logs, fixtures or SQLite. OAuth readonly first, incremental force-ssl for writes, OS keyring storage. Workflows reserve configurable endpoint/bucket budgets before any API call, including all bounded pages and writes; charge dispatched calls, release unused capacity and reset at Pacific calendar-day boundaries.

## Milestones and tasks
| Week | Role accountable | Deliverable / planned issue | Gate |
|---|---|---|---|
| 1 | Product owner + all contributors | SRS, source conflicts, acceptance criteria and >=10 distilled brain notes / ISSUE-01 | Requirements |
| 2 | Architect + security reviewer | provider/contracts, quota reservations, ADRs, approval threat model / ISSUE-02 | Design |
| 3 | Backend developer | fake/live read providers, parsing, ranking / ISSUE-03 | |
| 4 | Backend + AI integration developer | library recommendations/analytics, MCP tools / ISSUE-04 | |
| 5 | Security + backend developer | preview, trusted approval CLI, ledger, private writes / ISSUE-05 | |
| 6 | QA + all contributors | TQ1–TQ8 tests, CI, fault injection, skill evaluations / ISSUE-06 | TestingCI |
| 7 | Documentation + all contributors | Refine PARA brain notes, skills, traceability, demo / ISSUE-07 | |
| 8 | Human reviewer + all contributors | policy/OAuth decision, code review, release evidence / ISSUE-08 | Review |

Every member must make reviewable implementation, test, documentation and review contributions; assign real names at kickoff. Planned issue/PR IDs are placeholders, never represented as published URLs. Immediate local baseline implements all synthetic flows plus real API adapters without live credential validation.

## Validation
TQ1 unit tests: identifiers, duration parsing, TF-IDF, constraints, tool validation. TQ2 provider contract tests using fixtures and mocked official transport. TQ3 MCP stdio client E2E covering FR1–5. TQ4 malformed/private/deleted/missing tags, API quota/signup/auth/rate errors, partial/ambiguous writes. TQ5 deterministic fixture CI, separate manual/scheduled budget-limited live checks requiring secrets and policy clearance. TQ6 reject entire bounded workflow before first API request when budget insufficient. TQ7 stage-specific skill evaluations; TQ8 regression suite. Build, lint, tests, secret scanning, brain schema/link and skill frontmatter validation are CI requirements. PRs require human review. No live results may be claimed without actual evidence.

## Sources and open decisions
- https://developers.google.com/youtube/v3/docs and https://github.com/modelcontextprotocol/python-sdk
- https://developers.google.com/youtube/terms/developer-policies (III.E.4.h derived metrics release blocker)
- https://developers.google.com/youtube/v3/determine_quota_cost (versioned quota: search calls bucket and general units; configurable, no legacy hardcoded search=100)
- https://developers.google.com/youtube/v3/docs/videos/list (myRating=like, up to 1000)
- https://developers.google.com/identity/protocols/oauth2 (external Testing refresh-token expiry)
- Local Project_1_YouTube_MCP.pdf and SDLC_and_Workflow.pdf are primary academic requirements.

Policy clearance, real team roster, OAuth verification/deployment and live credentials are release dependencies, not fabricated completion claims.
