# 1 Delivery Objective
Build a local YouTube Video Intelligence MCP Server that demonstrates FR-1 through FR-5 safely and reproducibly. The first executable baseline uses synthetic fixtures so the team can develop ranking, analysis, constraints and approval without credentials. A live provider integrates official YouTube endpoints, with live derived features gated until the policy conflict recorded in the SRS is resolved.

The plan uses eight relative weeks and four assignable roles. It is a planning estimate, not a supplied institutional timetable. Week 1 starts when the team begins implementation. Actual names, capacity and submission dates must be entered at kickoff. All five features and five skills are required; optional hosted deployment, richer ranking and transcript processing must not displace them.
## 1.1 Completion Criteria
The project is ready for final review when the documented clean setup works, all mandatory acceptance cases pass, the five MCP feature workflows and product skill can be demonstrated, every requirement is traceable, and all stage artifacts have human review. A fixture demonstration proves application behavior; live authentication, API compatibility and account writes require separate recorded validation with an authorized account.

Local code generation does not establish that team contribution, GitHub PR review, live API testing or release approval has occurred. The delivery report shall distinguish implemented, tested, planned and externally dependent work.
## 1.2 Required Deliverables
| Stage | Submission package | Exit decision |
| --- | --- | --- |
| 1 Requirements | Template-based SRS with FR/NFR/SK; PARA vault; at least ten distilled notes; brain-ingest; AGENTS.md; repository and CI skeleton | Faculty/team review of scope, acceptance criteria and assumptions |
| 2 Design | Component and UML/ER diagrams; tool/provider contracts; ADRs citing notes; brain-refine and brain-query; first local-check | Architecture and threat-model review; fixture vertical slice works |
| 3 Testing and CI | Automated results, CI evidence, product skill and evaluations, defect/regression log, stage review notes | Mandatory behavior and negative cases pass; defects triaged |
| 4 Review | FR demonstration in an MCP client; product skill, local-check and brain-query live; traceability walkthrough; release tag/changelog | Human review and honest evidence of live versus fixture behavior |

# 2 Architecture and Technology
## 2.1 Proposed Stack
| Layer | Choice | Reason and validation |
| --- | --- | --- |
| Runtime | Python 3.12 or compatible supported version | Suitable for text scoring and testing; pin actual supported version |
| MCP | Official Python MCP SDK, stdio transport | Direct tools/resources; prove with SDK client and one user client |
| Validation | Pydantic and explicit domain checks | Structured arguments plus semantic bounds |
| YouTube integration | Official Data API v3 via provider adapter | Keeps endpoint behavior out of curation code |
| OAuth | Google desktop OAuth, PKCE, OS keyring | User authorization with secrets outside source and database |
| Persistence | SQLite, transactions and schema migrations | Small local deployment with durable approval and operation state |
| Ranking | TF-IDF cosine plus documented metadata rules | Deterministic, explainable and testable without a GPU |
| Testing and CI | pytest, mocked transport, SDK stdio client, GitHub Actions | Separate local logic, contracts and protocol behavior |
| Knowledge | Markdown PARA vault compatible with Obsidian | Versioned evidence, linked decisions and stage reviews |

Pin exact package versions after a compatibility spike. Do not assume older FastMCP examples match the installed SDK. Keep business logic independent of MCP decorators so an SDK update does not rewrite ranking or playlist safety.
## 2.2 Component Design
[Component architecture](architecture.md#components-and-trust-boundaries)

The MCP adapter validates transport inputs and returns structured results. Application services coordinate discovery, library analysis and playlist creation. The authorization service resolves credentials; the quota service reserves capacity; the proposal service enforces constraints and consent; the operation service persists write progress. Provider implementations supply synthetic or official API data through the same contract.

Only the trusted local approval command may record human consent. It must display the frozen account, privacy, ordered items and constraints and require deliberate user input. A tool invocation, scraped title or model-generated instruction cannot replace that action. A future client-native approval adapter requires an explicit trust-boundary design and tests.
## 2.3 Provider Contract
Define operations for fetching video/channel metadata, searching candidates, reading bounded library pages, creating a playlist, inserting items and reconciling an operation. Each operation returns normalized typed records and provider errors; no service may depend on raw Google JSON shape. Keep endpoint paths, pagination and OAuth headers inside the live adapter.

The synthetic adapter shall support success and fault scenarios deterministically. The live adapter shall use allowlisted official URLs, typed query parameters and bounded timeouts. Contract tests shall feed equivalent synthetic and mocked HTTP payloads through each adapter and compare normalized results.
## 2.4 Deployment Boundary
Initial deployment is a user-launched local process with a single selected profile. Run the server as the normal user, keep stdout for MCP and send diagnostics to stderr. Store the database outside the source tree by default and keep token values in the OS credential store. The browser is used for Google OAuth; there is no public server port in the baseline except a short-lived local OAuth callback.

Do not add Docker, a public web dashboard or a cloud database to the critical path. Hosted HTTP support would introduce authentication, session isolation, deployment secrets and operational costs that require a separate milestone.

# 3 Data and Workflow Design
## 3.1 Logical Data Model
[Entity model](architecture.md#logical-entity-relationship-model)

| Entity | Minimum fields | Integrity rule |
| --- | --- | --- |
| AccountProfile | profile ID, channel/account reference, granted scopes, token reference | No raw token columns; all private records have an owner |
| MetadataCache | entity type/ID, visibility scope, normalized payload, fetched_at, expires_at | Private cache keyed by account; TTL enforced |
| LibrarySnapshot | profile, source, observed_at, timestamp basis, coverage, items | No fabricated historical observations |
| Proposal | ID, owner, ordered item hash, title, privacy, constraints, expiry, status | Any content change creates a new version and invalidates approval |
| ProposalItem | proposal ID, position, video ID, duration, language evidence | Unique video per proposal; contiguous ordering |
| Approval | proposal ID/hash, owner, approved_at, consumed_at, trusted source | One-use approval of the exact current proposal |
| Operation | ID, proposal ID, state, playlist ID, last error, timestamps | Repeated ID returns existing state |
| OperationItem | operation ID, position, video ID, remote item ID, status | Persist after each known successful write |
| QuotaBucket | name, reset boundary, allowance, spent and reserved | Capacity changes atomically |
| QuotaReservation | workflow ID, bucket, reserved cost, consumed cost | Release unused capacity; retain attempted costs |

SQLite transactions protect proposal transitions, approval consumption and quota reservation. Network calls occur outside long-held database transactions, with durable intent before writes and results persisted afterwards. A crash between remote success and local persistence creates an ambiguous outcome requiring reconciliation.
## 3.2 Confirmed Playlist Workflow
[Playlist lifecycle diagram](architecture.md#state-transitions)

1. Normalize topic/seed, language and duration constraints. Reject invalid arguments without network I/O.
2. Reserve a bounded discovery budget, load eligible metadata and select candidates.
3. Save the exact preview with account, privacy, hash and fifteen-minute expiry.
4. Display the proposal; the human uses the trusted local approval action, rejects it or requests changes.
5. Reserve revalidation and write budget before any commit-phase API request. Revalidate duration and accessibility; material changes require a new preview.
6. Consume approval transactionally with creation of the operation record. Create one private playlist and insert the approved sequence.
7. Persist each known result. Return completed, partial or reconciliation-required state with the playlist URL when known.

Playlist creation and item insertion are separate remote operations and cannot be made one atomic Google transaction. Never report rollback unless a verified compensating operation occurred. Do not automatically delete a partially created playlist; show the user its actual state and safe recovery options.
## 3.3 Similarity and Recommendation Algorithms
For video similarity, normalize title, description and available tags. Build a TF-IDF representation over the seed and bounded candidate corpus, then compute cosine similarity. Apply hard eligibility filters before selection and stable ID tie-breaking after scoring. The starting score may be pure cosine; any weighted category or channel term must have a documented range and missing-value behavior.

For channels, combine the channel description with a bounded sample of public upload text, record the sample count and compare aggregate feature vectors. Avoid using popularity counts as a substitute for semantic relevance. For recommendations, construct a user preference vector from selected library sources, normalize contributions to avoid one large playlist dominating, and exclude already-known items by default.

Evaluate ranking on a small synthetic or permission-cleared reference set with human relevance labels. Proposed acceptance is at least three relevant items in the top five for each of five agreed seed topics. The team shall record the labels and reviewer rationale; it shall not invent a measured ranking score before evaluation.
## 3.4 Playlist Selection Algorithm
First discard unknown durations, overlong videos, duplicates, unsupported language and live/upcoming streams. Sort eligible candidates by deterministic relevance and choose a feasible subset. A bounded knapsack or greedy-plus-repair strategy may be used; record its tradeoff in an ADR. Hard requirements are sum of durations at most the total limit and every duration at most the per-video limit.

Use integer seconds throughout. A request for two hours is interpreted as an upper bound of 7,200 seconds unless the user specifies a minimum or exact target. Exact filling is not always possible. Return unused seconds, chosen count and warnings. A heuristic may produce a valid subset without claiming global optimality. Never relax language or duration silently.
## 3.5 Analysis Semantics
Compute channel/category distributions on deduplicated video records, and report unknown values. Duration bins use explicitly defined half-open boundaries, for example under five minutes, five to under ten, ten to under twenty, and twenty minutes or more. Report mean and median only over known durations, along with that count.

Time analysis must name its basis: video publication, playlist addition, subscription creation or local observation time. Comparisons use the same basis and comparable coverage. A change in the number of fetched pages is not automatically a change in user interest. Without actual historical snapshots or source timestamps, return insufficient history. Do not infer watch time, like time or a complete lifetime profile.

# 4 API and Quota Plan
## 4.1 Official API Mapping
| Capability | Official API methods | Bounds and limitations |
| --- | --- | --- |
| Video seed and metadata | videos.list | Batch IDs; duration is contentDetails metadata |
| Candidate discovery | search.list then videos.list | Bounded search calls and hydrated candidates |
| Channel resolution and sample | channels.list; playlistItems.list on uploads; videos.list | Handle/ID resolution; bounded sample |
| Liked videos | videos.list with myRating=like | Authorized; provider limit and pagination reported |
| Subscriptions | subscriptions.list with mine=true | Channels, not a watch-history source |
| Owned and supplied playlists | playlists.list; playlistItems.list | Do not promise enumeration of all UI-saved playlists |
| Playlist write | playlists.insert; playlistItems.insert | Each is an independently failing mutation |
| Summary | Title/description and other available metadata | Clearly labeled metadata summary; arbitrary captions excluded |

## 4.2 Cost Model and Reservations
The cost map shall be versioned and checked against the actual Google Cloud project. Current documentation separates search calls from general units. A simple illustrative plan using two searches, two video reads, one playlist creation and ten insertions costs two search-bucket calls and 552 general units before extra revalidation, pagination, retries or reconciliation. These additional calls must be reserved separately. [R4, R6 in the SRS]

Use a conservative upper bound for a complete bounded workflow before its first API call. A separate commit workflow may be budgeted after a proposal exists. If any bucket cannot cover the reservation, reject with zero provider calls. Deduct attempted calls even when the provider returns errors; release unused reservation capacity. Daily reset uses the provider’s Pacific-time boundary, not the laptop’s local midnight.

The local ledger cannot see consumption by unrelated applications. Display this limit, allow an operator-set safety reserve and stop on upstream quotaExceeded. Do not obtain extra projects to bypass limits. CI uses fixtures; a scheduled live smoke job should initially allow at most five search calls and 500 general units, with stricter configuration permitted.
## 4.3 Authentication and Privacy
Begin with authorized read access. Request the supported write scope only for the playlist feature, explain its breadth and enforce an application-level allowlist. Use the browser-based installed-app flow with PKCE and state. Refresh tokens belong in the OS keyring; a missing secure store must yield a setup failure. Reauthorization is expected when Testing-mode refresh tokens expire.

Use a 24-hour cache TTL for metadata and a documented deletion job. Refresh/delete stored API data within the applicable policy maximum; do not preserve private snapshots indefinitely for analytics. Offer local disconnect/data deletion and clarify that it does not remove playlists from YouTube. Keep private values out of logs, fixtures and AI-session notes.

# 5 Work Breakdown and Ownership
## 5.1 Roles
| Role | Accountable work | Cross-review duty |
| --- | --- | --- |
| A Product and architecture | SRS, plan, architecture, ADRs and scope decisions | Review algorithms and traceability |
| B Integration and security | Provider, OAuth, quota, trusted approval and writes | Review data handling and CI security |
| C Curation and analysis | Similarity, recommendation, constraints and analytics | Review provider normalization and fixtures |
| D Quality and delivery | Test strategy, MCP E2E, CI, skills, demonstration and release evidence | Review requirements and reproducibility |

These are responsibilities, not assumed people. With fewer members, combine roles and preserve independent human PR review. Every member must author brain notes, contribute meaningful commits, review changes and explain merged work. Rotate demonstration ownership so knowledge is shared.
## 5.2 Implementation Work Packages
| ID | Work and output | Owner | Dependency | Estimate |
| --- | --- | --- | --- | --- |
| W01 | Baseline requirements, issue map, PARA vault, ten notes, AGENTS.md and CI skeleton | A/D | None | 16 h |
| W02 | Architecture, provider/tool schemas, data model, threat model and ADRs | A/B | W01 | 20 h |
| W03 | OAuth, profile, keyring, safe config and reauthorization | B | W02 | 24 h |
| W04 | Fake/live provider, normalization, quota buckets, cache and error mapping | B | W02 | 32 h |
| W05 | Video IDs, duration parsing, video ranking and explanations | C | W04 fake contract | 20 h |
| W06 | Channel resolution, sampling and ranking | C | W04, W05 | 16 h |
| W07 | Library retrieval, recommendation signals and coverage | C/B | W03, W04, W05 | 24 h |
| W08 | Aggregate analysis, timestamp semantics and comparisons | C | W07 | 20 h |
| W09 | Constraint solver, immutable previews, trusted approval and write ledger | B/C | W03, W04, W05 | 36 h |
| W10 | Five skills, evaluations, evolving notes and skill documentation | A/D | W01; integrates W05–W09 | 16 h |
| W11 | Unit, integration, MCP E2E, security/regression tests and CI evidence | D/all | Starts W02; completes W09 | 32 h |
| W12 | Guides, traceability completion, demonstration, human review and release | A/D/all | W10, W11 | 16 h |

The base estimate is 272 person-hours. Add a 25 percent contingency of 68 hours for API integration, review and defect correction, giving 340 person-hours. Four people contributing about eleven hours per week for eight weeks provide 352 hours. These estimates must be revised after the first two weeks using actual throughput; the 12-hour margin is small.
## 5.3 Relative Schedule
| Week | Main focus | Concrete output and review |
| --- | --- | --- |
| 1 | W01 and early W02 | SRS, acceptance cases, ten research notes, brain-ingest, repo/CI skeleton; Stage 1 review |
| 2 | W02, W03 and W04 spike | Design diagrams, ADRs, provider and tool contracts, first local-check, brain-refine/query; Stage 2 review |
| 3 | W04 and W05; W11 continuous | Fixture-to-MCP vertical slice, parsers, quota rejection and video similarity |
| 4 | W06, W07 and W08 | Channel discovery, source-aware recommendations and qualified analysis |
| 5 | W09 and product skill | Constraint previews, human approval, partial-write recovery and synthetic E2E |
| 6 | W10 and W11 | Full negative tests, security checks, skill evaluations, defect log and CI evidence; Stage 3 review |
| 7 | Live integration readiness and W12 | Resolve external decisions where possible, authorize test account, bounded live checks, guides and rehearsal |
| 8 | Regression and final review | Demonstrate FRs and skills, trace one requirement, complete human review, changelog and tag; Stage 4 |

Critical path: requirements and contracts → provider/quota foundation → discovery and constraints → approval/write ledger → MCP E2E and review. OAuth setup is an external dependency that should start in Week 2. Testing and documentation run continuously; Week 6 consolidates evidence rather than starting testing.

# 6 Repository and Team Workflow
## 6.1 Proposed Structure
The repository shall separate source, tests, skills, evidence and knowledge. Exact module filenames may change as long as responsibilities remain clear.

| Path | Contents |
| --- | --- |
| src/youtube_mcp/ | MCP server, schemas, services, algorithms, provider, auth and storage |
| tests/ | Unit, provider-contract, integration, MCP E2E and security tests |
| tests/fixtures/ | Synthetic versioned scenarios and expected outcomes |
| skills/ | video-to-playlist, local-check, brain-ingest, brain-refine, brain-query |
| docs/ | SRS, plan, design, API/user guides, traceability, tests and defect log |
| docs/adr/ | Architecture decisions referencing distilled notes |
| brain/ | inbox, projects, areas, resources, archive, index.md and log.md |
| .github/workflows/ | Offline PR validation and separate quota-limited live smoke workflow |
| AGENTS.md | Repository boundaries, commands, review rules and secret restrictions |

## 6.2 GitHub Workflow
Create an issue for each work package and defect once a remote repository is configured. Use short-lived feature branches, meaningful incremental commits and PRs linked to requirement and issue IDs. Every PR includes what changed, validation evidence, affected brain notes and a human reviewer. Protect the main branch with required checks and at least one review; protect release tags through the agreed team process.

Do not fabricate issue URLs, reviews, commits or contributions. Planned IDs remain marked planned until real links exist. Changes to notes and skills follow the same review process as code. Significant AI assistance receives a concise ai-session note recording the goal, useful results, failures and human verification.
## 6.3 Continuous Integration
Every PR shall run environment setup from the lockfile, build/import validation, lint, automated tests, a secret scan, SKILL.md frontmatter/name checks and brain schema/link validation. Test jobs shall block live network access except explicit mocked transport. Reports shall retain failures and coverage so reviewers can reproduce results.

A separate scheduled/manual live workflow shall use a dedicated authorized test profile and strict quota configuration. It shall skip clearly when secrets or permission are unavailable, rather than label the skip as success. Ordinary live smoke testing is read-only. A write demonstration requires explicit human approval of a bounded test proposal; CI shall not synthesize that approval.
## 6.4 Second Brain Operations
At Stage 1, ingest at least ten distilled topics: project scope, MCP transport, tools/resources, YouTube endpoints, quota buckets, OAuth lifecycle, metadata similarity, library timestamp limits, playlist consent, testing, privacy and provider-policy conflict. Each note shall include type, author, date, source, summary and requirement links. Every ADR and skill shall cite at least one note.

brain-ingest records sources and summaries; brain-refine resolves duplicate and misplaced notes; brain-query answers with supporting links or states that evidence is missing. Keep [[wikilinks]] internally and real issue/PR links when available. Each stage ends with a note explaining what worked, what failed and what changes next.

# 7 Test and Acceptance Plan
## 7.1 Test Layers
| Layer | Representative cases | Evidence |
| --- | --- | --- |
| Unit | URL/ID parsing; ISO duration; TF-IDF ties; missing fields; constraints; hash/expiry; quota math | Deterministic assertions and coverage |
| Integration | Provider mapping; cache ownership; SQLite transactions; OAuth refresh; partial writes | Synthetic or mocked transport tests |
| MCP system | Initialize, list tools/resources, call FR-1 through FR-5 and inspect structured results | Actual stdio client/server test |
| Security | Injection in metadata, arbitrary URLs, wrong-account approval, expired/replayed approvals, redaction | Zero-write/zero-leak assertions |
| Performance | Ranking 100 candidates, cached calls and workflow timeouts | Environment and percentile report |
| Skills | Happy path, refused action, missing evidence, broken setup and partial outcome | Evaluation transcript and rubric |
| Live smoke | Official metadata reads and OAuth with a fixed quota cap | Dated output, quota usage and environment |

## 7.2 Required Failure Scenarios
| Scenario | Expected behavior |
| --- | --- |
| Malformed video/channel ID | Validation error before provider access |
| Private/deleted seed | Clear inaccessible/not-found response; no invented result |
| Missing tags or language | Ranking handles tags; strict language excludes unknown |
| Quota insufficient locally | Entire bounded workflow rejected before first API call |
| Upstream quotaExceeded | Stop further calls; report reset/recovery and consumed attempts |
| youtubeSignupRequired | Explain channel requirement; preserve accurate operation state |
| Expired access or refresh token | Refresh safely or request reauthorization; no infinite retry |
| Rate limiting | Bounded safe retry within reserved quota and deadline |
| Metadata prompt injection | Metadata remains data; no approval or permission change |
| Changed/expired proposal | Reject old approval; require new preview |
| Crash or uncertain insert | Persist ambiguous state; reconcile before replay |
| Empty library or unsupported time comparison | Explicit insufficient-data outcome |

## 7.3 Feature Acceptance Scenarios
AT-01: Given a fixture seed, find similar videos with stable expected order, no seed/duplicates and clear missing metadata. AT-02: Resolve a channel handle and rank alternative channels with sample coverage. AT-03: Show how selected likes, subscriptions and playlist signals influence recommendations while excluding known items. AT-04: Produce exact fixture aggregates and only supported period comparisons. AT-05: Propose a playlist satisfying every hard limit, reject an unapproved write, approve locally and create the exact ordered result. AT-06 covers authorization and profile isolation. AT-07 verifies quota reservation and zero calls on insufficient budget.

For every significant defect, add a minimal regression scenario before closing the issue. Record the triggering input, expected/actual behavior, severity, fix reference and test. Do not substitute a high coverage percentage for explicit approval, quota and partial-failure assertions.
## 7.4 Skill Evaluation Rubric
Each evaluation records inputs, expected sequence, tools called, output, safety outcome and pass/fail. video-to-playlist must label summary evidence, stop before approval, preserve constraints and report actual creation state. local-check must report failures honestly. brain-query must cite sources and admit missing evidence. brain-refine must preserve provenance. brain-ingest must create a valid linked note without secrets.

Run evaluations before every stage submission for the skills available at that stage; rerun affected evaluations after significant changes. A written skill file without an evaluation is incomplete evidence.

# 8 Risks and Decisions
| Risk | Likelihood and impact | Mitigation and owner |
| --- | --- | --- |
| Derived-data policy conflicts with brief | High impact; unresolved | A tracks provider clarification; synthetic algorithm evidence; live gate |
| Quota changes or shared project consumption | Medium likelihood, high impact | B uses dated cost map, buckets, atomic reservations and safety reserve |
| OAuth setup or seven-day Testing expiry | High likelihood, medium impact | B starts early; reauthorization guide; fixture fallback |
| Approval bypass or accidental public playlist | Low expected likelihood, high impact | B isolates trusted approval, binds exact proposal and defaults private |
| Ambiguous write produces duplicates | Medium likelihood, high impact | B persists intent/results, reconciles and avoids blind retry |
| Weak metadata and language evidence | High likelihood, medium impact | C reports coverage, unknowns and strict filtering |
| Unsupported engagement timeline | High likelihood, medium impact | C uses actual timestamps and refuses invented history |
| SDK/client incompatibility | Medium likelihood, medium impact | D runs early stdio integration and pins versions |
| Team falls behind estimates | Medium likelihood, high impact | A reviews weekly; remove optional scope; retain mandatory features |

Initial ADRs should address local stdio and Python, provider isolation, deterministic similarity, timestamp semantics, trusted approval, quota reservations and partial writes. Every ADR records alternatives, consequences, requirement links and at least one distilled note. Changes affecting security or user-visible scope require a new or superseding ADR.

# 9 Demonstration and Handover
## 9.1 Demonstration Sequence
1. Show setup/version information and run local-check with a fixture profile.
2. Call FR-1 and FR-2 through an MCP client and explain the ranking evidence.
3. Run FR-3 and FR-4 on a synthetic authorized library; show missing data and timestamp labels.
4. Run video-to-playlist from a seed, display the metadata summary and strict preview, then demonstrate rejection causing zero writes.
5. Generate a fresh proposal, approve it through the trusted local action and show the resulting synthetic or authorized live playlist and analysis, clearly identifying the mode.
6. Demonstrate insufficient quota or token expiry and the recovery behavior.
7. Run brain-query and trace one requirement through note, ADR, issue, PR, code and test. Show only links that actually exist.

## 9.2 Release Checklist
Confirm all mandatory tests pass, any implementation gaps are listed, setup is reproducible, the SRS and tool schemas match behavior, skills have current evaluations, notes and links validate, secrets are absent and the human reviewer has approved the release. Record remaining external blockers, create the changelog and tag only when the team’s review process is complete.

Handover includes editable SRS and plan, source and lockfile, test/CI commands, user/developer guides, architecture diagrams, ADRs, traceability, skills and brain notes. Credentials are configured by the user outside the repository. The source PDFs and template remain unchanged.

