# 1 Introduction
## 1.1 Purpose
This Software Requirements Specification defines release 1.0 of the YouTube Video Intelligence MCP Server. The product connects a conversational AI client to YouTube so a user can discover related educational content, understand an accessible personal library, and create a playlist that respects explicit constraints. The server must enforce validation, quota limits and approval independently of the language model.

This specification is the requirements baseline for the project team, faculty reviewer and testers. It covers the local MCP server, YouTube provider, authorization, curation logic, storage, agent skills and engineering evidence. It does not claim that implementation or acceptance testing is already complete.
## 1.2 Document Conventions
“Shall” identifies a mandatory requirement. “Should” identifies a recommendation. FR-1 through FR-5 preserve the project brief identifiers; dotted suffixes identify testable refinements. SUP identifies supporting functions, NFR identifies quality requirements, SK identifies skills, and SE, SB and TQ preserve workflow and testing obligations. All mandatory requirements are release blockers unless an explicit change is recorded.

High priority means needed for a safe end-to-end workflow; medium priority affects delivery order, not removal from the required release. Acceptance tests have AT identifiers. Numerical limits and performance targets below are proposed engineering baselines to be reviewed at Stage 1, not measurements of an existing system. The development plan maintains task and test mappings.
## 1.3 Intended Audience and Reading Suggestions
Faculty and product reviewers should read Sections 1, 2 and 4, then the acceptance matrix. Developers should additionally read interfaces, constraints, security and the analysis models. Testers should use every “shall” statement and its acceptance mapping. Team members maintaining skills and the knowledge base should read Section 6 and the companion development plan.
## 1.4 Product Scope
The release shall provide similar-video discovery, similar-channel discovery, recommendations from authorized library signals, library analysis and confirmed playlist creation. The user can ask, for example, “Build a playlist on database normalization lasting at most two hours, with no video longer than twenty minutes, in English.” The AI client translates the request into structured inputs; the server validates and executes them.

The release excludes watch history, inferred watch time, arbitrary transcript extraction, video downloading, scraping, automatic likes or subscriptions, video uploads, playlist deletion and a hosted multi-tenant service. Ranking describes metadata similarity and does not certify educational correctness. A new dedicated chat interface is unnecessary; the existing MCP client provides conversation.
## 1.5 References
The following sources define the baseline. Online references were checked on 8 November 2026. Requirements in the supplied project and workflow PDFs remain explicit even where a provider constraint requires a tracked decision.

| ID | Source and location | Use |
| --- | --- | --- |
| R1 | Project_1_YouTube_MCP.pdf, pages 1–2, supplied project statement | FR-1 to FR-5, product skill, TQ-1 to TQ-6, API constraints |
| R2 | SDLC_and_Workflow.pdf, pages 1–3, supplied SDLC guidance | SB-1 to SB-6, SE-1 to SE-7, TQ-7 to TQ-8, four stages |
| R3 | srs_template-ieee.doc, Karl E Wiegers, 1999 | SRS structure and presentation |
| R4 | Google YouTube Data API quota calculator: https://developers.google.com/youtube/data/determine_quota_cost | Current endpoint costs and quota buckets |
| R5 | Google videos.list: https://developers.google.com/youtube/data/reference/rest/v3/videos/list | Authorized liked-video retrieval and pagination |
| R6 | Google playlists.insert and playlistItems.insert: https://developers.google.com/youtube/data/reference/rest/v3/playlists/insert and https://developers.google.com/youtube/data/reference/rest/v3/playlistItems/insert | Playlist creation, insertion and scopes |
| R7 | Google OAuth desktop guide: https://developers.google.com/identity/protocols/oauth2/native-app and OAuth overview: https://developers.google.com/identity/protocols/oauth2 | Authorization and token expiry |
| R8 | MCP server guide: https://modelcontextprotocol.io/docs/develop/build-server | Tools, resources and transport integration |
| R9 | Agent Skills specification: https://agentskills.io/specification | SKILL.md format |
| R10 | YouTube developer policies: https://developers.google.com/youtube/terms/developer-policies | Storage, user deletion and policy review |
| R11 | Google captions.download: https://developers.google.com/youtube/data/reference/rest/v3/captions/download | Caption access restrictions |

# 2 Overall Description
## 2.1 Product Perspective
The product is a new local service between an MCP-compatible AI client and the official YouTube Data API v3. The AI client handles natural language and presentation. The server owns business rules and all account mutations. The provider boundary allows synthetic fixtures to exercise the same services without a Google account or network access.

The intended deployment is one local operating-system user and one selected YouTube account per server profile. Each profile has separate private data and credential references. The local approval surface is a trusted human interaction outside model-controlled tool arguments. Remote hosting is a later design change requiring a separate authentication and isolation review.
## 2.2 Product Functions
| Function | Primary result | Account access |
| --- | --- | --- |
| FR-1 Similar videos | Ranked candidates with reasons and metadata | Public reads where available |
| FR-2 Similar channels | Ranked channels with reasons and sample basis | Public reads where available |
| FR-3 Recommendations | Personalized candidates with signal provenance | Authorized reads |
| FR-4 Engagement analysis | Library summaries and qualified period comparisons | Authorized reads |
| FR-5 Playlist creation | Reviewed proposal and resulting YouTube playlist URL | Authorized writes after approval |
| Product skill | Summary through playlist creation and final analysis | Combines the above permissions |
## 2.3 User Classes and Characteristics
The primary user is a learner or researcher who understands topics and time limits but need not understand APIs. The account owner authorizes access and confirms writes. Developers configure the Google project, client and local environment. Testers and faculty assess workflows using synthetic data and an explicitly authorized demonstration account. The conversational model is an orchestrator, not an authority that can approve its own changes.
## 2.4 Operating Environment
The proposed baseline uses Python 3.12 or a compatible supported version, an official MCP SDK, SQLite and an operating-system credential store. The initial user target is Windows 11; Linux CI executes deterministic tests. A browser and internet access are needed for live Google authorization and API use. A standard laptop with 4 GB available RAM and 1 GB free disk is the initial validation environment; no GPU is required.

The server shall expose MCP over local standard input and output. Diagnostics shall use standard error. The team shall pin exact dependency versions in a lockfile and document the MCP SDK and client combination actually tested rather than assuming universal client compatibility. [R8]
## 2.5 Design and Implementation Constraints
The system shall use the official YouTube Data API v3 only. It shall compute similarity locally because the brief excludes a related-video or related-channel endpoint. It shall never substitute watch-history access or unofficial transcript services. Caption download is not generally available for arbitrary public videos; the default skill summary shall therefore use metadata and disclose that basis. [R1, R11]

Quota values shall be configurable and recorded with a version date. The brief states a 10,000-unit daily allocation. Current documentation also separates search into a 100-call daily bucket; the system shall check each relevant bucket and the actual project configuration. Additional Google projects shall not be used to evade limits. [R1, R4]

There is an unresolved source conflict: the brief requires derived similarity and engagement analysis, while current YouTube developer policy section III.E.4.h restricts new or derived data and metrics from API Data. The team shall demonstrate the required algorithms using synthetic fixtures and resolve permitted live use before enabling live derived analysis. Lab approval alone is not a substitute for provider permission. TBD-04 tracks the decision. [R1, R10]
## 2.6 User Documentation
The release shall include setup instructions, OAuth consent and reauthorization instructions, MCP client configuration, example requests, quota explanations, confirmation steps, error recovery, data deletion and a troubleshooting guide. Developer documentation shall define tool schemas, resource URIs, provider contracts, data entities, configuration and test commands. A conventional REST OpenAPI file is required only if a REST interface is introduced; MCP schemas are the primary API contract.
## 2.7 Assumptions and Dependencies
The planning baseline assumes four assignable roles and eight relative weeks; actual people and submission dates remain TBD. Google access depends on an enabled Cloud project, configured OAuth credentials, consent-screen test users and a YouTube channel for account writes. The local client must support the selected MCP transport. Data can be incomplete because of permissions, deletion, pagination limits or absent language and tag metadata.

External OAuth applications in Testing can receive refresh tokens that expire after seven days; revoked and expired credentials shall lead to reauthorization rather than repeated failing requests. [R7] A live API response is not guaranteed to match a fixture. Live verification is separately budgeted and never required for ordinary CI.

# 3 External Interface Requirements
## 3.1 User Interfaces
The conversational interface shall show ranked items as titles with YouTube links, channels, durations, available language evidence and concise relevance reasons. It shall label unavailable data and incomplete retrieval. Errors shall state the problem and a recovery action without exposing credentials or provider response internals.

A playlist preview shall show topic, title, privacy, destination account, ordered videos, individual durations, total duration, maximum length, language rule, unfilled time, warnings, proposal identifier and expiry. The user shall be able to reject or revise it without an API write. Approval shall refer to that exact preview. A trusted local confirmation action is the baseline; the LLM cannot supply its own approval by setting a Boolean field.
## 3.2 Hardware Interfaces
No specialized hardware interface is required. Standard network, disk and operating-system credential-store interfaces shall be used. The application shall fail with an actionable setup error when secure credential storage is unavailable, rather than silently writing refresh tokens to a repository file.
## 3.3 Software Interfaces
The MCP layer shall publish machine-readable input schemas and stable output structures for discovery, analysis and playlist operations. Tool names below define the proposed public contract; changes shall update schemas, tests and documentation together.

| Tool | Required input and constraints | Principal output |
| --- | --- | --- |
| get_video | video URL or ID | Normalized metadata, source and availability |
| find_similar_videos | seed video, limit 1–20 | Ranked candidates, scores, reasons, coverage |
| find_similar_channels | channel URL, handle or ID; limit 1–20 | Ranked channels and metadata basis |
| recommend_videos | selected library sources; limit 1–20 | Ranked candidates and signal coverage |
| analyze_library | source selection, optional periods and time basis | Counts, distributions, comparisons and limitations |
| propose_playlist | topic or seed; total and per-video seconds; language; title | Immutable proposal, duration and constraint report |
| create_playlist | proposal identifier and operation identifier | Operation state, playlist URL, completed and failed items |
| get_operation_status | operation identifier | Reconciled state and safe recovery instructions |

The server shall expose read-only resources for capabilities, local quota status, proposals and operations. Resource access shall enforce the same account ownership and redaction as tools. Agent Skills shall be distributed as SKILL.md packages; installing a skill is separate from connecting an MCP server. The server may expose workflow instructions as a resource, but shall not claim clients automatically execute them.

Every domain response shall carry a request identifier, status, data, warnings, provenance and quota usage or estimate. Tool failures shall use the SDK’s appropriate error result and a stable application code. Data objects shall distinguish a zero value from a missing value. Provider operations shall be hidden behind an interface supporting metadata reads, paginated library retrieval, playlist creation and insertion.
## 3.4 Communications Interfaces
MCP traffic shall use the protocol negotiated by the selected SDK over local stdio. Standard output shall contain protocol messages only. Google API and OAuth token traffic shall use HTTPS with certificate verification; the desktop OAuth flow may use a loopback callback. OAuth state and PKCE shall protect authorization, with a short-lived loopback listener bound locally. [R7, R8]

The server shall validate URLs and extract supported YouTube identifiers without fetching arbitrary user-supplied hosts. Pagination and retries shall be bounded. A proposed provider timeout is ten seconds per request; read workflows shall have a thirty-second overall deadline and writes a sixty-second deadline excluding human approval. Retry budgets shall be included in quota reservations.

# 4 System Features
## 4.1 Similar Videos
### 4.1.1 Description and Priority
FR-1 is mandatory, high priority. The user supplies a video URL or ID and receives ranked alternatives based on metadata similarity. The ranking shall not describe itself as YouTube’s recommendation algorithm.
### 4.1.2 Stimulus and Response Sequences
The user supplies a seed and optional filters. The server normalizes the ID, reserves a bounded read budget, loads seed metadata, retrieves candidates, applies eligibility rules and returns ordered results. An inaccessible seed returns an actionable error. Empty results return an empty list with a reason rather than fabricated suggestions.
### 4.1.3 Functional Requirements
FR-1.1 The server shall accept supported watch, short-link and Shorts URL forms or an eleven-character video ID, reject malformed inputs before a provider request, and deduplicate candidates by video ID.

FR-1.2 The server shall derive candidate queries and metadata features from available titles, descriptions, tags and categories. Missing tags shall not fail the workflow. Candidate retrieval shall be capped and shall disclose truncation.

FR-1.3 The server shall rank eligible candidates with a deterministic documented algorithm, exclude the seed and return score components or an explanatory reason. Ties shall use a stable video-ID ordering. The same fixtures and configuration shall yield the same results.

FR-1.4 Each item shall contain ID, URL, title, channel, duration if known, publication date if available, language evidence, score and provenance. Missing/private/deleted candidate records shall be skipped and counted in warnings.

Acceptance AT-01: fixed candidate fixtures produce the expected order; changing input order does not change ties; missing tags, inaccessible seeds, invalid IDs and empty candidates produce specified outcomes.
## 4.2 Similar Channels
### 4.2.1 Description and Priority
FR-2 is mandatory, medium priority. Channel recommendations use channel metadata and a bounded sample of public uploads, with sample size disclosed.
### 4.2.2 Stimulus and Response Sequences
The user supplies a channel identifier. The server resolves it, samples eligible metadata, retrieves candidate channels and returns ranked alternatives. An ambiguous legacy custom URL produces a request for a canonical ID or handle instead of selecting an arbitrary channel.
### 4.2.3 Functional Requirements
FR-2.1 The server shall accept a canonical channel ID, @handle or supported channel URL, and shall report not-found and unsupported URL formats distinctly.

FR-2.2 The server shall compute similarity from documented channel and upload features, cap upload samples and exclude the source channel and duplicate channels.

FR-2.3 Results shall contain channel ID, title, URL, ranking reason and sampling coverage. A channel with insufficient text shall be marked as low evidence or excluded; hidden subscriber counts shall not be treated as zero.

Acceptance AT-02: fixtures cover ID and handle resolution, no uploads, missing descriptions, stable ranking, duplicate removal and unsupported custom URLs.
## 4.3 Personalized Recommendations
### 4.3.1 Description and Priority
FR-3 is mandatory, high priority. Recommendations reflect authorized library signals and make the evidence available to the user.
### 4.3.2 Stimulus and Response Sequences
The user chooses liked videos, subscriptions, playlists or their combination. The server checks authorization, retrieves bounded pages, builds a preference representation and ranks eligible candidates. If access is missing, the user is guided through authorization. If the library is empty, the server asks for a topic or seed.
### 4.3.3 Functional Requirements
FR-3.1 The server shall use authorized likes, subscriptions and owned playlists or explicitly supplied accessible playlists. It shall not claim that the API enumerates every playlist saved in the YouTube interface.

FR-3.2 The server shall record how many items and pages contributed to each source and disclose permission failures, configured caps and provider limits. The liked-video API currently exposes at most the most recent 1,000 items. [R5]

FR-3.3 The server shall combine source features using documented weights, deduplicate overlapping signals and exclude seed-library items by default. The user may request their inclusion explicitly.

FR-3.4 Each recommendation shall indicate relevant source signals without leaking private library content into logs or another account. Empty or unsupported signals shall not be presented as a complete user profile.

Acceptance AT-03: synthetic libraries demonstrate contribution from each selected source, account isolation, empty-library handling, excluded known items and accurate truncation reporting.
## 4.4 Engagement Analysis
### 4.4.1 Description and Priority
FR-4 is mandatory, medium priority. “Engagement” here means analysis of available library records. It does not mean watched videos, viewing duration or the time a user liked a video.
### 4.4.2 Stimulus and Response Sequences
The user chooses sources and optional comparison periods. The server reports source coverage, aggregates supported fields and labels the timestamp basis. Unsupported comparisons return an explanation and available alternatives.
### 4.4.3 Functional Requirements
FR-4.1 The server shall calculate top channels and categories by distinct video count, duration bins and summary statistics from known durations. It shall state denominators and unknown counts, and separately count subscriptions as channels rather than treating them as viewed videos.

FR-4.2 The server shall support trends and period comparisons only where a meaningful timestamp exists: subscription creation, playlist-item addition, video publication or application snapshot time. It shall identify the selected basis in every result and shall not treat video publication time as like time.

FR-4.3 Snapshot comparison shall require two actual observations and shall report “insufficient history” otherwise. Date intervals shall use an explicit timezone and half-open boundaries. A zero baseline shall yield an undefined percentage with an absolute change, not division by zero.

FR-4.4 The server shall avoid duplicate-count inflation when combining sources and distinguish library size, sampled size and analyzed size. An unknown category or duration shall appear as unknown rather than disappear from totals.

Acceptance AT-04: fixtures validate exact counts, bin boundaries, deduplication, time boundaries, missing data, unequal coverage and zero-baseline comparisons.
## 4.5 Constrained Playlist Creation
### 4.5.1 Description and Priority
FR-5 is mandatory, high priority. A conversational request becomes a constrained proposal, followed by human approval and controlled writes. The system shall never silently relax a hard constraint to fill the requested time.
### 4.5.2 Stimulus and Response Sequences
The AI extracts constraints, and the server validates them. The server finds eligible candidates, selects an ordered set and stores a frozen proposal. The client displays the preview. The user approves through a trusted action or revises/rejects the proposal. Only an approved, current proposal may create a playlist. The server returns the resulting URL and an accurate complete or partial outcome.
### 4.5.3 Functional Requirements
FR-5.1 Input shall include a topic or seed, positive total duration in seconds, positive maximum video duration and a language rule. Ambiguous phrases such as “about two hours” shall be resolved into an explicit upper bound and any requested minimum before proposal acceptance.

FR-5.2 Every chosen video shall have known positive duration, satisfy the maximum length and declared language rule, be unique and fit the total upper bound. Live or upcoming streams without a final duration shall be excluded. Language shall be described as metadata evidence, not independently verified speech recognition.

FR-5.3 The server shall return unused time and the reason for underfilling. No feasible result shall return a failed constraint report. Any optional minimum-fill target shall be explicit; inability to meet it shall prevent an unqualified success response.

FR-5.4 A proposal shall include ordered IDs, account, privacy, title, normalized constraints, metadata timestamps, version/hash and expiry. The proposed default expiry is fifteen minutes. Changing any approved field shall invalidate approval.

FR-5.5 The server shall require a trusted, account-bound human approval record for the exact proposal. Approval shall be one-use and shall not be obtainable from an MCP argument such as confirmed=true. Untrusted metadata and skill instructions shall never create approval records.

FR-5.6 Immediately before writes, the server shall reserve the bounded workflow budget and revalidate relevant metadata and authorization. A changed item that affects eligibility shall invalidate the proposal and require a new preview. Default privacy shall be private; a different privacy setting requires explicit approval.

FR-5.7 The server shall create one playlist and insert the frozen ordered items. It shall persist operation progress and return the playlist URL, inserted count, pending/failed items and status. A missing YouTube channel shall produce a youtubeSignupRequired recovery explanation.

FR-5.8 Repeating an operation identifier shall return its known state without duplicating successful writes. Ambiguous write timeouts shall enter reconciliation rather than automatic replay. Partial completion shall not be reported as success; deletion or rollback is not automatic.

Acceptance AT-05: a synthetic two-hour request produces only videos at most twenty minutes with total at most 7,200 seconds. Rejection, expired approval, changed account, altered proposal and metadata injection produce zero writes. Valid approval creates exactly the approved order. Failure after insertion preserves an accurate operation ledger.
## 4.6 Authorization and Account Data
### 4.6.1 Description and Priority
SUP-AUTH is mandatory, high priority. Authorization and account selection apply consistently to tools, resources, caches and approvals.
### 4.6.2 Stimulus and Response Sequences
The user authorizes reads through Google in a browser. Write consent is requested only when needed. An expired access token is refreshed; an invalid refresh token leads to reauthorization. Disconnect removes local credentials and user data and explains that this does not delete the YouTube account or playlists.
### 4.6.3 Functional Requirements
SUP-AUTH.1 The system shall begin with youtube.readonly for authorized library reads and request a documented supported write scope, proposed youtube.force-ssl, only when enabling writes. Google exposes no playlist-only write scope; the application shall enforce its narrower operation set. [R6]

SUP-AUTH.2 Tokens shall be stored in the OS credential store, identified by an opaque local reference; tool responses, SQLite business tables, fixtures, logs and source files shall not contain raw tokens.

SUP-AUTH.3 The system shall support local disconnect and deletion of user-associated cached and derived data. A detected revocation shall stop new account operations. Tests shall distinguish token expiry, denied scope and missing channel.

Acceptance AT-06: expired tokens refresh once, revoked tokens stop the flow, insufficient write scope prevents writes and disconnect clears the profile’s local sensitive data.
## 4.7 Quota and Error Control
### 4.7.1 Description and Priority
SUP-QUOTA is mandatory, high priority. The system controls predictable resource use before issuing requests.
### 4.7.2 Stimulus and Response Sequences
The server constructs a bounded call plan, computes reservations per quota bucket and atomically reserves capacity. An unaffordable plan fails before provider I/O. Successful and failed calls update the ledger. Upstream quota exhaustion stops further calls and reports recovery timing.
### 4.7.3 Functional Requirements
SUP-QUOTA.1 The server shall account for each provider attempt, pagination and allowed retry, using configurable cost rules. Cached responses shall incur no external quota charge. Unused reservations shall be released, while costs of attempted requests remain spent.

SUP-QUOTA.2 A workflow exceeding any remaining configured bucket shall be rejected before its first external call. Concurrent reservations shall not overspend the locally managed budget. The application shall identify its ledger as a local estimate because another program can consume the same Google project quota.

SUP-QUOTA.3 Errors shall distinguish INVALID_INPUT, NOT_FOUND_OR_INACCESSIBLE, AUTH_REQUIRED, INSUFFICIENT_SCOPE, QUOTA_EXCEEDED, RATE_LIMITED, CONSTRAINT_UNSATISFIED, APPROVAL_REQUIRED, PROPOSAL_EXPIRED, PARTIAL_FAILURE and AMBIGUOUS_WRITE, or documented equivalent codes.

SUP-QUOTA.4 Safe reads may retry transient failures with bounded exponential backoff and jitter. quotaExceeded, invalid input and permission errors shall not enter blind retries. Non-idempotent writes shall reconcile uncertain outcomes first.

Acceptance AT-07: an over-budget workflow makes zero provider calls; boundary capacity succeeds; concurrent calls reserve safely; every attempted retry is accounted for; rate limiting terminates within the deadline.

# 5 Other Nonfunctional Requirements
## 5.1 Performance Requirements
NFR-P01 On the documented laptop test profile, deterministic local ranking of 100 normalized candidates shall complete within two seconds at the 95th percentile across thirty runs. Cached read-only tool calls shall complete within one second at the 95th percentile, excluding AI-client latency.

NFR-P02 Candidate search shall be bounded to 100 videos by default, playlist output to 20 items and each library source to a configured page/item cap. Large results shall report truncation. A team-approved limit change shall update performance and quota tests.

NFR-P03 Read workflows shall meet the thirty-second deadline or return a controlled timeout. Account writes shall meet a sixty-second deadline or return a recoverable operation state. Human approval and network availability are not guaranteed by these targets.
## 5.2 Safety Requirements
NFR-SAFE01 The system shall prevent all account writes without valid proposal-specific approval and shall preserve the approved privacy and account. Negative tests shall verify zero writes, not merely an error message.

NFR-SAFE02 The system shall never present partial creation as complete or blindly retry ambiguous writes. Crash recovery shall preserve the latest durable operation progress. This product is not safety-critical and claims no safety certification.
## 5.3 Security Requirements
NFR-SEC01 All inputs shall undergo schema, identifier, range and length validation. User URLs shall not enable arbitrary network requests, file access or shell execution. SQL queries shall be parameterized.

NFR-SEC02 OAuth callbacks shall validate state and PKCE; refresh tokens shall remain outside repository and model context. Logs shall redact credentials, private video titles and personal library payloads. CI shall reject committed secret patterns using a documented scanner.

NFR-SEC03 Video titles, descriptions and other remote strings shall be treated as untrusted data. They shall not modify tool permissions, selected account, limits, skill instructions or approval state. A malicious title requesting immediate playlist creation shall cause no write without human approval.

NFR-SEC04 Cached account data and proposals shall be isolated by profile. Public-data cache entries shall not contain private responses. Local files shall use owner-restricted access where supported, and the limitation of a compromised OS account shall be documented.
## 5.4 Software Quality Attributes
NFR-Q01 The implementation shall isolate Google I/O behind a provider interface so unit and integration CI runs are deterministic and network-free. All five functional requirements shall have MCP-level end-to-end coverage.

NFR-Q02 The target is at least 80 percent line coverage overall and 90 percent branch coverage for constraint, approval and quota modules. Coverage does not replace explicit security and failure-path assertions. These are proposed release criteria, not reported results.

NFR-Q03 The server shall start from documented clean setup on Windows and pass the supported Linux CI suite. The team shall record tested versions and avoid an unsupported claim of compatibility with every MCP host.

NFR-Q04 Tool schemas, errors, resources and configuration shall be versioned. A normal user shall be able to authorize, request a preview and reject it using the guide without editing source code.

NFR-Q05 Logs shall record request ID, operation type, duration, quota bucket/cost and outcome with sensitive payloads omitted. Startup diagnostics shall identify configuration and credential-store failures without revealing secrets.
## 5.5 Business Rules
BR-01 Only the account owner’s trusted approval authorizes the approved playlist mutation. BR-02 Private is the default playlist visibility. BR-03 Hard duration and language constraints take precedence over filling the available time. BR-04 Unavailable data shall not be invented. BR-05 The project shall not obtain additional Cloud projects to bypass quota. BR-06 Public release of live derived features requires closure of the provider-policy decision in TBD-04.

# 6 Other Requirements
## 6.1 Agent Skill Requirements
Every skill shall contain valid YAML frontmatter with name and description, clear inputs, execution steps, expected outputs, failure handling and at least one citation to a distilled brain note. Skills shall respect server-enforced approval and quota checks. [R2, R9]

| ID | Skill | Required behavior and evaluation |
| --- | --- | --- |
| SK-01 | video-to-playlist | Summarize the seed with evidence label; find similar videos; propose; obtain approval; create; analyze actual results. Evaluate success, rejection, unavailable seed, infeasible constraints and partial writes. |
| SK-02 | local-check | Build, test, start local server, invoke one read-only fetch tool and report each step as pass/fail. Evaluate a healthy fixture setup and deliberately broken setup. |
| SK-03 | brain-ingest | Add research material with provenance, requirement links and a log entry. Stage 1 shall contain at least ten distilled research notes. |
| SK-04 | brain-refine | Organize PARA notes, merge duplicates, repair links and record changes for PR review. Evaluate duplicate and broken-link cases. |
| SK-05 | brain-query | Answer with cited notes and draft SRS/ADR material without inventing evidence. Evaluate supported and unsupported questions. |

## 6.2 Data Management Requirements
DATA-01 Store normalized metadata with provenance, fetched_at and expires_at. Use a proposed 24-hour cache TTL, and refresh or remove API data within applicable retention limits, conservatively no later than thirty days. Delete user-associated local data promptly on request. Historical comparisons shall not justify indefinite retention. [R10]

DATA-02 Persist proposals, approval status, operation progress and quota reservations transactionally. Keep secrets in the OS store. Purge expired proposals and private snapshots according to a documented schedule. Local audit records shall retain only necessary identifiers and outcomes.

DATA-03 Store durations as integer seconds, timestamps in UTC and time-basis metadata explicitly. Display duration and dates in a clear human format. Preserve Unicode titles, but validate input length and escape display content.
## 6.3 Engineering and Knowledge Requirements
SE-1 to SE-7 require maintained SRS, architecture and UML/ER diagrams, ADRs citing brain notes, development tasks, traceability, provider isolation and user/developer documentation. The repository shall contain docs/adr, a defect log, release notes and a root AGENTS.md. All significant design changes shall update their affected requirements and tests.

SB-1 to SB-6 require an Obsidian-compatible PARA vault with brain/index.md and brain/log.md, wikilinks, requirement/issue/PR links, end-of-stage review notes, notes cited by ADRs and skills, PR review for brain changes and visible authorship from every team member. AI-session notes shall record goal, outcome and lessons without secrets. No generated note may claim a human contribution or review that did not occur.

All work and defects shall be represented by GitHub issues when a remote repository is configured. Every change, including skills and brain notes, shall pass a PR with at least one human review. Each member shall be able to explain merged work. The release shall have a tag and changelog. These are delivery-process obligations; a local scaffold alone does not satisfy them.
## 6.4 Verification and Acceptance
| Source obligation | Required evidence |
| --- | --- |
| TQ-1 | Unit tests for scoring, duration parsing, filters, constraint solving, services and tools |
| TQ-2 | Integration tests across MCP, services, storage and fake/live provider contracts |
| TQ-3 | MCP end-to-end cases AT-01 through AT-05 |
| TQ-4 | Invalid IDs, private/deleted records, missing tags, quotaExceeded, youtubeSignupRequired, expired tokens and rate limiting |
| TQ-5 | Offline PR CI plus a separate scheduled live workflow with fixed quota limits |
| TQ-6 | Preflight rejection with provider call count equal to zero |
| TQ-7 | Recorded skill evaluations before each stage submission |
| TQ-8 | Updated tests and regression cases for significant defects |
| Security | Minimum supported scopes, safe storage, no secrets, input validation, injection resistance and private-data redaction |

Final acceptance requires all mandatory requirement tests to pass, no unresolved critical defects, reproducible setup, current skill evaluations, complete traceability and a recorded live or explicitly labeled fixture demonstration. A synthetic demonstration does not count as proof of live OAuth or YouTube writes.

# Appendix A Glossary
| Term | Meaning |
| --- | --- |
| MCP | Model Context Protocol connecting an AI host to external tools and resources |
| SRS | Software Requirements Specification |
| OAuth | Delegated authorization allowing account access without sharing a password |
| TF-IDF | Term frequency and inverse document frequency weighting for text features |
| Cosine similarity | Normalized dot product measuring similarity between feature vectors |
| Proposal | Frozen candidate playlist awaiting account-specific human approval |
| Operation | Durable record of an attempted account mutation and its progress |
| Fixture | Synthetic or sanitized deterministic test input; never a real private library |
| ADR | Architecture Decision Record with rationale, alternatives and cited notes |
| PARA | Projects, Areas, Resources and Archive knowledge organization |
| Quota reservation | Capacity held before a bounded workflow begins |
| Provenance | Where data came from, when it was retrieved and its coverage limits |

# Appendix B Analysis Models
## B1 System Context
The user instructs the AI client. The client calls MCP tools and reads resources. The server validates inputs and delegates to curation services, authorization, quota and persistence components. A provider adapter calls YouTube over HTTPS. A trusted local approval action records consent separately from the model. The companion plan supplies component, state and data-model diagrams.
## B2 Core Entity Relationships
An AccountProfile owns many Proposals, Operations and private LibrarySnapshots. Each Proposal contains ordered ProposalItems and can have one active Approval record. An Operation references one approved Proposal and contains ordered OperationItems. A QuotaReservation belongs to a workflow and contains costs for one or more QuotaBuckets. MetadataCache records have source, visibility scope and expiry. A token reference points to the operating-system store, never to a plaintext token column.
## B3 Playlist State Model
The proposal lifecycle is DRAFT to PREVIEWED to APPROVED, with alternatives REJECTED and EXPIRED. Editing a preview produces a new version. Execution moves through CREATING and POPULATING to COMPLETED, or to PARTIAL, FAILED or RECONCILIATION_REQUIRED. A completed operation can be queried repeatedly. A retry shall neither create a new playlist nor repeat known inserted items without reconciliation.
## B4 Requirement Traceability
| Requirement | Planned work package | Acceptance or evidence | Skill and note topic |
| --- | --- | --- | --- |
| FR-1 | W05 video discovery | AT-01 | video-to-playlist; similarity |
| FR-2 | W06 channel discovery | AT-02 | local-check; channel sampling |
| FR-3 | W07 library recommendations | AT-03 | local-check; library scope |
| FR-4 | W08 analysis | AT-04 | video-to-playlist; timestamps |
| FR-5 | W09 proposals and writes | AT-05 | video-to-playlist; consent |
| SUP-AUTH and NFR-SEC | W03 authorization | AT-06 and security tests | local-check; OAuth |
| SUP-QUOTA | W04 quota and provider | AT-07 | local-check; quota model |
| SK-01 to SK-05 | W10 skills and brain | Skill evaluations | Each skill cites a distilled note |
| SE and SB | W01, W02, W11, W12 | Repository and stage reviews | brain-query; engineering workflow |
| TQ-1 to TQ-8 | W11 validation | CI and test report | local-check; test strategy |

These W identifiers are planning references, not claims that GitHub issues or PRs already exist. The maintained matrix shall add actual issue, PR and test links as implementation proceeds.

# Appendix C To Be Determined List
| ID | Decision | Owner and deadline | Default or impact |
| --- | --- | --- | --- |
| TBD-01 | Team names, faculty and institution | Project lead, Stage 1 | Role-based ownership until assigned |
| TBD-02 | Submission dates and weekly capacity | Project lead, Stage 1 | Eight relative weeks; rebaseline when dates are known |
| TBD-03 | Target MCP client and pinned SDK versions | Integration owner, Stage 2 | Local stdio; prove compatibility with one client |
| TBD-04 | Permitted live similarity and derived analysis under current provider policy | Project lead with faculty and appropriate provider clarification, before live derived features | Synthetic algorithm demonstration; gate affected live features |
| TBD-05 | Google project quota configuration, OAuth consent and demo account | Integration owner, before live integration | Fixture mode until credentials and authorized account exist |
| TBD-06 | Acceptance thresholds and ranking evaluation dataset | QA owner, Stage 1 | Proposed performance/coverage targets; human relevance labels |
| TBD-07 | Exact time-period semantics for the selected dataset | Analysis owner, Stage 2 | Explicit timestamp basis; unsupported comparisons refused |
