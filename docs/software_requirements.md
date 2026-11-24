# YouTube Video Intelligence MCP Server SRS

Version 1.3 | Mega Knight | 12 November 2026

This is the maintained Markdown transcription of the supplied [final SRS](../inputs/MegaKnight_YouTube_MCP_Final_SRS.docx). The Word document remains unchanged. The earlier repository SRS is retained as [historical reference](software_requirements_previous.md). Word page numbers and its table of contents are omitted from this transcription.

### Revision History

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 5 November 2026 | Initial SRS prepared for team review. |
| 1.1 | 6 November 2026 | Team review completed. |
| 1.2 | 9 November 2026 | Minor wording and formatting changes. |
| 1.3 | 12 November 2026 | Reorganized and condensed for clarity; requirements checked against the project brief and SDLC guidelines. |

Document status: Review draft for team verification. Proposed targets and unresolved decisions are identified in the relevant sections and Appendix C.

## 1 Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) describes Version 1.3 of the YouTube Video Intelligence MCP Server. The system connects an MCP-compatible conversational AI client to the official YouTube Data API v3. It supports video and channel discovery, recommendations based on data the user has authorized, analysis of available library information, and playlist creation subject to user approval.

This document is intended for the project team, faculty reviewers, developers and testers. It defines the expected system behaviour, external interfaces, constraints, quality requirements, agent skills and verification evidence.

### 1.2 Document Conventions

The word “shall” indicates a mandatory requirement. “Should” indicates a recommendation. FR identifies a core functional requirement; SUP identifies a supporting function; NFR identifies a non-functional requirement; SK identifies an agent skill; SE and SB identify software-engineering and Second Brain obligations; TQ identifies a testing requirement; AT identifies an acceptance test. A requirement identifier is retained so that it can be linked to implementation work and tests.

Priority is stated as High or Medium. All five core functional requirements remain in the project scope. Numerical performance and coverage values are proposed targets, not measured results. Any unresolved decision is listed as TBD in Appendix C.

### 1.3 Intended Audience and Reading Suggestions

Faculty and project reviewers should read Sections 1, 2 and 4 first. Developers should also read Sections 3, 5 and 6. Testers should use the functional requirements, acceptance tests and verification requirements. Team members working on agent skills and the knowledge base should read Section 6.

### 1.4 Product Scope

The system aims to reduce the time spent manually finding related educational videos and assembling playlists. A user can provide a topic or seed video and request a playlist with limits such as total duration, maximum video length and language. The AI client converts the request into structured inputs; the MCP server validates those inputs, prepares a preview and performs account changes only after explicit approval.

The project does not provide watch-history access, inferred watch time, video downloads, scraping, arbitrary transcript extraction, automatic likes or subscriptions, video uploads, playlist deletion or a hosted multi-user service. Similarity is calculated from available metadata and does not prove educational quality. A separate chat interface is not part of this release.

### 1.5 References

| ID | Reference | Purpose |
| --- | --- | --- |
| R1 | YouTube Video Intelligence MCP Server Project Specification, Software Engineering Laboratory, 2026. | Core functions, skills, tests and API constraints. |
| R2 | AI-Assisted Software Development Life Cycle (SDLC), 2026. | SE, SB, TQ and stage deliverables. |
| R3 | srs_template-ieee.doc, Karl E. Wiegers, 1999. | SRS structure and section guidance. |
| R4 | YouTube Data API quota calculator: developers.google.com/youtube/data/determine_quota_cost | Quota planning. |
| R5 | YouTube Data API videos.list reference. | Authorized liked-video retrieval and pagination. |
| R6 | YouTube Data API playlists.insert and playlistItems.insert references. | Playlist creation and write operations. |
| R7 | Google OAuth 2.0 native-app and overview documentation. | Authorization and token handling. |
| R8 | Model Context Protocol server guide: modelcontextprotocol.io/docs/develop/build-server | MCP tools, resources and transport. |
| R9 | Agent Skills specification: agentskills.io/specification | SKILL.md structure. |
| R10 | YouTube Developer Policies: developers.google.com/youtube/terms/developer-policies | API data use and retention policy. |
| R11 | YouTube Data API captions.download reference. | Caption access limitations. |

## 2 Overall Description

### 2.1 Product Perspective

The product is a local service between an MCP-compatible AI client and YouTube. The AI client handles the conversation and presents results. The MCP server validates requests, applies project rules, manages quota and authorization, and controls all account-changing operations. A provider interface separates YouTube API calls from the application logic so that tests can use fixtures without a live account or network connection.

The initial deployment is intended for one local operating-system user and one selected YouTube account per profile. Private data and credential references must remain separated by profile. A trusted human approval action must be separate from model-generated tool arguments. Hosting the service remotely would require a separate security and account-isolation review.

### 2.2 Product Functions

| Function | Main result | Access |
| --- | --- | --- |
| FR-1 Similar videos | Ranked video candidates with metadata and reasons. | Public metadata where available. |
| FR-2 Similar channels | Ranked channels with sampling information. | Public metadata where available. |
| FR-3 Recommendations | Personalized candidates based on selected library sources. | Authorized reads. |
| FR-4 Engagement analysis | Counts, distributions and supported comparisons. | Authorized reads. |
| FR-5 Playlist creation | Preview and resulting playlist URL. | Authorized writes after approval. |
| video-to-playlist skill | Seed summary, discovery, proposal, confirmation and playlist analysis. | Combines required permissions. |

### 2.3 User Classes and Characteristics

- Learner or researcher: provides topics, seed videos and playlist constraints; does not need to understand API details.

- Account owner: authorizes access, selects the account and approves playlist creation.

- Developer: configures the Google Cloud project, OAuth credentials, MCP client and local environment.

- Tester or faculty reviewer: checks the system using synthetic fixtures and, where approved, a demonstration account.

- AI client: interprets natural-language requests and calls tools; it cannot approve its own account changes.

### 2.4 Operating Environment

The proposed baseline is Python 3.12 or a compatible supported version, an official MCP SDK, SQLite and the operating-system credential store. Windows 11 is the initial user environment; Linux is used for deterministic CI tests. A browser and internet connection are required for live Google authorization and API access. The initial validation target is a standard laptop with 4 GB available RAM and 1 GB free disk; no GPU is required. Exact dependency and client versions must be recorded after testing.

### 2.5 Design and Implementation Constraints

- Only the official YouTube Data API v3 may be used. Scraping and unofficial APIs are not permitted.

- The API has no native related-video or related-channel endpoint; similarity must be calculated by the project from available metadata.

- The API does not provide watch history. The system must not claim to analyse watched videos or watch time.

- Quota costs and applicable quota buckets must be checked before requests. The project must not create extra Google Cloud projects to bypass limits.

- Caption downloads are restricted; summaries must identify when they are based on metadata rather than video transcripts.

- Live use of derived similarity and engagement metrics must remain gated until the policy question in TBD-04 is resolved.

### 2.6 User Documentation

The release shall include setup instructions, OAuth authorization and reauthorization steps, MCP client configuration, example requests, quota guidance, playlist confirmation steps, error recovery, local data deletion and troubleshooting. Developer documentation shall describe tool schemas, resources, provider contracts, data entities, configuration and test commands.

### 2.7 Assumptions and Dependencies

The plan assumes four team members and a three-week delivery schedule across four SDLC stages. Live access depends on an enabled Google Cloud project, configured OAuth credentials, consent-screen test users and a YouTube channel for playlist writes. The selected MCP client must support the chosen transport. Results may be incomplete because of permissions, deleted or private records, pagination limits, or missing tags and language metadata. OAuth refresh tokens in Testing mode may expire after seven days, so reauthorization must be supported.

## 3 External Interface Requirements

### 3.1 User Interfaces

The user interacts through an MCP-compatible conversational client. Results shall include titles, YouTube links, channel names, durations where available, language evidence and short relevance reasons. Missing data and incomplete retrieval must be identified. Error messages shall explain the problem and a possible recovery step without exposing credentials or internal provider details.

Before playlist creation, the client shall display a preview containing the topic, playlist title, destination account, privacy setting, ordered videos, individual and total durations, maximum video length, language rule, unused time, warnings, proposal identifier and expiry. The user must be able to reject or revise the preview without causing an API write. Approval must apply to that exact preview.

### 3.2 Hardware Interfaces

No specialized hardware is required. The system uses standard network, disk and operating-system credential-store interfaces. If secure credential storage is unavailable, the application shall show a setup error rather than saving refresh tokens in a repository file.

### 3.3 Software Interfaces

The MCP server shall publish machine-readable input schemas and stable output structures. The following tool names form the proposed interface. Changes to a tool schema must be reflected in tests and documentation.

| Tool | Input | Output |
| --- | --- | --- |
| get_video | Video URL or ID. | Normalized metadata and availability. |
| find_similar_videos | Seed video; result limit 1–20. | Ranked candidates, scores and reasons. |
| find_similar_channels | Channel ID, @handle or supported URL; limit 1–20. | Ranked channels and metadata basis. |
| recommend_videos | Selected library sources; limit 1–20. | Ranked candidates and source coverage. |
| analyze_library | Sources, optional periods and time basis. | Counts, distributions, comparisons and limitations. |
| propose_playlist | Topic or seed, total duration, per-video limit, language and title. | Frozen proposal and constraint report. |
| create_playlist | Proposal ID and operation ID. | Operation state, playlist URL and item status. |
| get_operation_status | Operation ID. | Current operation state and recovery guidance. |

The server shall also provide read-only resources for capabilities, quota status, proposals and operations. Access to resources must follow the same account ownership and redaction rules as tools. Agent Skills are delivered as SKILL.md packages; installing a skill is separate from connecting to the MCP server.

Each domain response shall include a request identifier, status, data, warnings, provenance and quota usage or estimate. Missing values must be distinguishable from zero values. Provider operations shall be isolated behind an interface for metadata reads, paginated library retrieval, playlist creation and item insertion.

### 3.4 Communications Interfaces

MCP communication shall use the transport supported by the selected SDK; the initial plan is local standard input/output (stdio). Standard output shall contain protocol messages only, while diagnostics go to standard error. YouTube API and OAuth traffic shall use HTTPS with certificate verification. The desktop OAuth flow shall validate state and use PKCE with a short-lived local callback.

The server shall validate YouTube URLs and extract supported identifiers without making arbitrary requests to user-supplied hosts. Pagination and retries shall be bounded. Proposed limits are ten seconds per provider request, thirty seconds for read workflows and sixty seconds for writes, excluding human approval. Retry attempts must be included in quota reservations.

## 4 System Features

### 4.1 Similar Videos

#### 4.1.1 Description and Priority

FR-1 is mandatory and High priority. The user supplies a video URL or ID and receives ranked alternatives based on available metadata. The result must not be described as YouTube's own recommendation output.

#### 4.1.2 Stimulus and Response

The user submits a seed video and optional filters. The server validates the identifier, reserves a bounded read budget, retrieves seed metadata and candidate metadata, ranks eligible candidates and returns the results. An inaccessible seed produces an actionable error. If no candidates qualify, the server returns an empty result with an explanation.

#### 4.1.3 Functional Requirements

FR-1.1 The server shall accept supported YouTube watch, short-link and Shorts URLs or an eleven-character video ID. Malformed inputs shall be rejected before a provider request.

FR-1.2 The server shall use available titles, descriptions, tags and categories to form candidate searches and metadata features. Missing tags shall not stop the workflow. Candidate retrieval shall be capped and truncation shall be reported.

FR-1.3 The server shall rank eligible candidates using a documented, deterministic method. It shall exclude the seed, provide a score or reason, and use a stable tie-break rule.

FR-1.4 Each result shall include video ID, URL, title, channel, duration and publication date when available, language evidence, score and provenance. Private, deleted or inaccessible candidates shall be skipped and counted in warnings.

Acceptance AT-01: fixtures shall verify expected ranking, stable ties, missing tags, invalid IDs, inaccessible seeds and empty candidate sets.

### 4.2 Similar Channels

#### 4.2.1 Description and Priority

FR-2 is mandatory and Medium priority. Channel similarity is based on channel metadata and a limited sample of public uploads. The sample size and available evidence shall be reported.

#### 4.2.2 Stimulus and Response

The user provides a channel ID, handle or supported URL. The server resolves the channel, samples eligible metadata, retrieves candidate channels and returns a ranked list. If a legacy custom URL cannot be resolved reliably, the user is asked for a canonical ID or handle.

#### 4.2.3 Functional Requirements

FR-2.1 The server shall accept a canonical channel ID, @handle or supported channel URL and distinguish not-found errors from unsupported URL formats.

FR-2.2 The server shall calculate similarity from documented channel and upload features, limit the upload sample, and remove the source channel and duplicate candidates.

FR-2.3 Results shall include channel ID, title, URL, ranking reason and sample coverage. Insufficient text shall be marked as low evidence or excluded. A hidden subscriber count shall not be treated as zero.

Acceptance AT-02: fixtures shall cover ID and handle resolution, channels with no uploads, missing descriptions, duplicate removal, stable ranking and unsupported custom URLs.

### 4.3 Personalized Recommendations

#### 4.3.1 Description and Priority

FR-3 is mandatory and High priority. Recommendations shall use only the library information the user has authorized and shall explain which sources contributed to the results.

#### 4.3.2 Stimulus and Response

The user selects liked videos, subscriptions, playlists or a combination. The server checks authorization, retrieves a bounded number of pages, builds a preference representation and ranks candidates. If permission is missing, the user is guided to authorize. If the selected library is empty, the system asks for a topic or seed video.

#### 4.3.3 Functional Requirements

FR-3.1 The server shall use authorized liked videos, subscriptions and owned or explicitly supplied accessible playlists. It shall not claim to enumerate every playlist saved in the YouTube interface.

FR-3.2 The server shall report the number of items and pages used for each source, including permission failures, configured caps and API limits. The liked-video endpoint may expose at most the most recent 1,000 items.

FR-3.3 The server shall combine source features using documented weights, remove duplicate signals and exclude items already in the selected library by default. Users may request their inclusion.

FR-3.4 Each recommendation shall identify its contributing source signals. Private library content shall not appear in logs or another account's results. Empty or unsupported sources shall not be described as a complete user profile.

Acceptance AT-03: synthetic libraries shall verify each source's contribution, account isolation, empty-library handling, duplicate removal and truncation reporting.

### 4.4 Engagement Analysis

#### 4.4.1 Description and Priority

FR-4 is mandatory and Medium priority. In this SRS, engagement analysis means analysis of available library records. It does not mean watch history, viewing duration or the time at which a user liked a video.

#### 4.4.2 Stimulus and Response

The user selects data sources and optional comparison periods. The server calculates supported aggregates, reports source coverage and identifies the timestamp basis. If the requested comparison is not supported by available data, the system explains why.

#### 4.4.3 Functional Requirements

FR-4.1 The server shall calculate top channels and categories by distinct video count, duration groups and summary statistics for known durations. It shall report denominators and unknown values.

FR-4.2 Trends and period comparisons shall use only meaningful timestamps, such as subscription creation, playlist-item addition, video publication or application snapshot time. The selected basis shall be stated; publication time shall not be presented as like time.

FR-4.3 Snapshot comparison shall require two actual observations. Otherwise, the system shall report insufficient history. Date ranges shall use an explicit timezone and consistent interval boundaries. A zero baseline shall be reported without division by zero.

FR-4.4 Combined sources shall not inflate counts through duplicates. The result shall distinguish total library size, sampled size and analyzed size. Unknown categories and durations shall remain visible as unknown.

Acceptance AT-04: fixtures shall verify counts, duration groups, duplicate handling, date boundaries, missing values, unequal source coverage and zero-baseline comparisons.

### 4.5 Constrained Playlist Creation

#### 4.5.1 Description and Priority

FR-5 is mandatory and High priority. A natural-language request is converted into a playlist proposal. The user reviews the proposal and explicitly approves it before any playlist is created. Hard constraints must never be silently relaxed to fill the requested time.

#### 4.5.2 Stimulus and Response

The AI client extracts the requested topic, total duration, maximum video length and language. The server validates the constraints, finds eligible candidates, selects an ordered set and saves a fixed proposal. The client displays the preview. The user may approve, reject or request changes. Only a valid approval for the current proposal permits account writes.

#### 4.5.3 Functional Requirements

FR-5.1 The request shall contain a topic or seed, positive total duration in seconds, positive maximum video duration and a language rule. Ambiguous requests such as “about two hours” must be converted to explicit limits before a proposal is accepted.

FR-5.2 Every selected video shall have a known positive duration, satisfy the maximum length and language rule, be unique and fit within the total duration. Live or upcoming streams without a final duration shall be excluded. Language is based on available metadata evidence, not independent speech recognition.

FR-5.3 The proposal shall show unused time and explain why the target could not be filled. If no feasible result exists, the server shall return a failed constraint report. Any minimum-fill target must be explicit.

FR-5.4 A proposal shall record ordered video IDs, destination account, privacy, title, normalized constraints, metadata timestamps, version or hash and expiry. The proposed default expiry is fifteen minutes. Editing an approved field shall invalidate approval.

FR-5.5 The server shall require a trusted, account-bound human approval for the exact proposal. Approval shall be single-use and shall not be accepted from a model-controlled argument such as confirmed=true. Remote metadata and skill instructions shall never create approval.

FR-5.6 Before writing, the server shall reserve quota and recheck authorization and relevant metadata. A material change shall invalidate the proposal and require a new preview. Private shall be the default visibility; any other setting requires explicit approval.

FR-5.7 The server shall create one playlist and insert the approved items in order. It shall record progress and return the playlist URL, inserted count, pending or failed items and final status. A missing YouTube channel shall produce a youtubeSignupRequired recovery message.

FR-5.8 Repeating an operation ID shall return its known state without duplicating successful writes. Uncertain write timeouts shall be reconciled before another attempt. Partial completion shall not be reported as full success; rollback or deletion is not automatic.

Acceptance AT-05: a synthetic two-hour request shall contain only videos of twenty minutes or less and a total no greater than 7,200 seconds. Rejection, expired approval, account changes, altered proposals and metadata injection shall cause zero writes. Valid approval shall create the approved order.

### 4.6 Authorization and Account Data

#### 4.6.1 Description and Priority

SUP-AUTH is mandatory and High priority. Authorization and account selection apply consistently to tools, resources, caches and approval records.

#### 4.6.2 Stimulus and Response

The user authorizes read access through Google's browser flow. Write permission is requested only when playlist creation is enabled. Expired access tokens may be refreshed; invalid or revoked credentials require reauthorization. Disconnecting removes local credentials and user-associated data but does not delete the user's YouTube account or playlists.

#### 4.6.3 Functional Requirements

SUP-AUTH.1 The system shall use the youtube.readonly scope for authorized library reads. A supported write scope, proposed as youtube.force-ssl, shall be requested only when writes are enabled. The application shall enforce a narrower set of allowed operations.

SUP-AUTH.2 Tokens shall be stored in the operating-system credential store and referenced by an opaque local identifier. Raw tokens shall not appear in tool responses, SQLite business tables, fixtures, logs or source files.

SUP-AUTH.3 The system shall support local disconnect and deletion of user-associated cached and derived data. Revoked authorization shall stop new account operations. Tests shall distinguish token expiry, denied scope and missing channel.

Acceptance AT-06: tests shall verify one refresh attempt for expired tokens, stopping after revocation, blocking writes without scope and clearing local sensitive data on disconnect.

### 4.7 Quota and Error Control

#### 4.7.1 Description and Priority

SUP-QUOTA is mandatory and High priority. The system shall estimate and reserve the resources needed for a workflow before sending provider requests.

#### 4.7.2 Stimulus and Response

The server builds a bounded call plan, calculates cost for each applicable quota bucket and reserves capacity. If the workflow exceeds the remaining budget, it is rejected before provider access. Successful and failed attempts update the local ledger.

#### 4.7.3 Functional Requirements

SUP-QUOTA.1 The server shall account for provider attempts, pagination and allowed retries using configurable cost rules. Cached responses shall not be charged as new external calls. Unused reservations shall be released.

SUP-QUOTA.2 A workflow that exceeds any configured remaining bucket shall be rejected before its first external call. Concurrent reservations shall not overspend the local budget. The ledger shall be described as an estimate because other applications may use the same Google project quota.

SUP-QUOTA.3 Errors shall use stable codes, including INVALID_INPUT, NOT_FOUND_OR_INACCESSIBLE, AUTH_REQUIRED, INSUFFICIENT_SCOPE, QUOTA_EXCEEDED, RATE_LIMITED, CONSTRAINT_UNSATISFIED, APPROVAL_REQUIRED, PROPOSAL_EXPIRED, PARTIAL_FAILURE and AMBIGUOUS_WRITE.

SUP-QUOTA.4 Safe reads may retry temporary failures with bounded backoff. Quota, input and permission errors shall not be blindly retried. Uncertain non-idempotent writes shall be reconciled first.

Acceptance AT-07: an over-budget workflow shall make zero provider calls; boundary capacity shall be handled correctly; concurrent reservations shall remain within the local limit; retries shall be accounted for.

## 5 Other Nonfunctional Requirements

### 5.1 Performance Requirements

NFR-P01 Local ranking of 100 normalized candidates shall complete within two seconds at the 95th percentile over thirty runs on the documented test laptop. Cached read-only calls shall complete within one second at the 95th percentile, excluding AI-client latency.

NFR-P02 Candidate search shall be limited to 100 videos by default, playlist output to 20 items and each library source to a configured page or item cap. Truncated results shall be identified.

NFR-P03 Read workflows shall complete within thirty seconds or return a controlled timeout. Account writes shall complete within sixty seconds or return a recoverable operation state. Human approval and network availability are outside these targets.

### 5.2 Safety Requirements

NFR-SAFE01 No account write shall occur without valid approval for the exact proposal. The approved account and privacy setting shall be preserved. Negative tests shall verify that no provider write occurred.

NFR-SAFE02 Partial playlist creation shall not be reported as complete. Uncertain writes shall not be blindly repeated. Operation progress shall be saved so the system can recover after a crash. The product is not safety-critical and claims no safety certification.

### 5.3 Security Requirements

NFR-SEC01 Inputs shall be checked for schema, identifier, range and length. User URLs shall not enable arbitrary network requests, file access or shell execution. SQL queries shall use parameters.

NFR-SEC02 OAuth callbacks shall validate state and PKCE. Refresh tokens shall remain outside the repository and model context. Logs shall omit credentials, private video titles and personal library payloads. CI shall scan for committed secrets.

NFR-SEC03 Video titles, descriptions and other remote text shall be treated as untrusted data. Such text shall not change permissions, account selection, limits, skill instructions or approval state.

NFR-SEC04 Cached account data and proposals shall be separated by profile. Public cache entries shall not contain private responses. Local files shall use owner-restricted access where supported.

### 5.4 Software Quality Attributes

NFR-Q01 Google API calls shall be isolated behind a provider interface so tests can run with fixtures and without network access. All five functional requirements shall have MCP-level end-to-end coverage.

NFR-Q02 Proposed coverage targets are at least 80% line coverage overall and 90% branch coverage for constraint, approval and quota modules. Coverage does not replace explicit failure and security tests.

NFR-Q03 The server shall start from documented setup on Windows and pass the supported Linux CI suite. The team shall record the exact versions tested.

NFR-Q04 Tool schemas, errors, resources and configuration shall be versioned. A normal user shall be able to authorize, request a preview and reject it using the user guide without editing source code.

NFR-Q05 Logs shall record request ID, operation type, duration, quota cost and outcome while omitting sensitive payloads. Startup diagnostics shall identify configuration errors without revealing secrets.

### 5.5 Business Rules

- BR-01 Only trusted approval from the account owner authorizes the proposed playlist change.

- BR-02 Private is the default playlist visibility.

- BR-03 Hard duration and language constraints take priority over filling the requested time.

- BR-04 Missing or unavailable data shall not be invented.

- BR-05 Additional Google Cloud projects shall not be created to bypass quota limits.

- BR-06 Live derived features remain disabled until the policy decision in TBD-04 is closed.

## 6 Other Requirements

### 6.1 Agent Skill Requirements

Each skill shall use valid YAML frontmatter containing a name and description. It shall document inputs, steps, expected outputs and failure handling, and cite at least one distilled Second Brain note. Skills must follow the server's approval and quota controls.

| ID / Skill | Required behaviour and evaluation |
| --- | --- |
| SK-01 video-to-playlist | Summarize the seed with a clear evidence label; find similar videos; prepare a proposal; obtain approval; create the playlist; analyze the result. Test success, rejection, unavailable seed, infeasible constraints and partial writes. |
| SK-02 local-check | Build the project, run automated tests, start the local server, invoke one read-only fetch tool and report pass/fail for each step. Test both healthy and deliberately broken setups. |
| SK-03 brain-ingest | Add research material with source information, requirement links and a log entry. Stage 1 requires at least ten distilled research notes. |
| SK-04 brain-refine | Organize notes using PARA, merge duplicates, repair links and record changes for PR review. Test duplicate and broken-link cases. |
| SK-05 brain-query | Answer questions and draft SRS or ADR material using cited notes. It must identify unsupported questions rather than inventing evidence. |

### 6.2 Data Management Requirements

DATA-01 Normalized metadata shall include provenance, retrieval time and expiry. A proposed cache lifetime is 24 hours. API data shall be refreshed or removed within applicable retention limits, conservatively no later than thirty days. User-associated local data shall be deleted promptly on request.

DATA-02 Proposals, approval status, operation progress and quota reservations shall be stored transactionally. Secrets shall remain in the operating-system credential store. Expired proposals and private snapshots shall be purged according to a documented schedule.

DATA-03 Durations shall be stored as integer seconds and timestamps in UTC with an explicit time basis. The system shall preserve Unicode titles and validate input length.

### 6.3 Engineering and Knowledge Requirements

SE-1 to SE-7 require a maintained SRS; architecture and design documents with suitable UML or ER diagrams; Architecture Decision Records (ADRs) in docs/adr citing Second Brain notes; a development plan and task breakdown; a traceability matrix linking requirements, issues, pull requests, tests, skills and notes; a provider interface for external dependencies; and user and developer documentation.

SB-1 to SB-6 require an Obsidian-compatible PARA vault with brain/index.md and brain/log.md, linked notes, requirement/issue/PR references, end-of-stage review notes, note citations in ADRs and skills, PR review for brain changes and visible contributions from every team member. AI-session notes shall record goals and outcomes without secrets.

The repository shall use meaningful incremental commits, documented branches, GitHub Issues for work and defects, pull requests with at least one human review, release tags and a changelog. CI shall run build, lint, tests, secret scanning and validation of skill files and brain-note links. Every team member shall be able to explain the work they contribute.

### 6.4 Verification and Acceptance

| ID | Required evidence |
| --- | --- |
| TQ-1 | Unit tests for scoring, duration parsing, filtering, constraints, services and MCP tools. |
| TQ-2 | Integration tests across MCP, services, storage and provider contracts. |
| TQ-3 | End-to-end tests for FR-1 through FR-5 through the MCP interface. |
| TQ-4 | Negative tests for invalid IDs, private/deleted records, missing tags, quotaExceeded, youtubeSignupRequired, expired tokens and rate limiting. |
| TQ-5 | Pull-request CI uses fixtures or mocks; live API tests run separately with a fixed quota budget. |
| TQ-6 | Quota preflight rejects an over-budget workflow before any provider call. |
| TQ-7 | Skill evaluations are run and recorded before each stage submission. |
| TQ-8 | Tests are maintained as the system changes; significant defects receive regression tests. |
| Security | Test OAuth scopes and storage, secret handling, input validation, prompt injection and personal-data redaction. |

Final acceptance requires mandatory tests to pass, no unresolved critical defects, reproducible setup, current skill evaluations, traceability and a demonstration clearly labelled as live or fixture-based. A fixture demonstration does not prove live OAuth or YouTube writes.

## Appendix A: Glossary

| Term | Meaning |
| --- | --- |
| MCP | Model Context Protocol; connects an AI host to external tools and resources. |
| SRS | Software Requirements Specification. |
| OAuth | Delegated authorization that allows account access without sharing the user's password. |
| TF-IDF | Term frequency–inverse document frequency weighting for text features. |
| Cosine similarity | A normalized dot product used to compare feature vectors. |
| Proposal | A fixed playlist candidate awaiting approval for a specific account. |
| Operation | A saved record of an account-changing action and its progress. |
| Fixture | Synthetic or sanitized test data; it must not contain a real private library. |
| ADR | Architecture Decision Record describing a significant design decision and its rationale. |
| PARA | Projects, Areas, Resources and Archive; a method for organizing knowledge. |
| Quota reservation | Capacity held before a bounded API workflow begins. |
| Provenance | Information about where data came from, when it was retrieved and its limitations. |

## Appendix B: Analysis Models

### B1 System Context

The user gives instructions to the AI client. The client calls MCP tools and reads resources. The server validates requests and passes work to curation, authorization, quota and storage components. A provider adapter communicates with YouTube over HTTPS. A trusted local approval action records user consent separately from model-controlled tool arguments.

### B2 Core Entity Relationships

An AccountProfile owns proposals, operations and private library snapshots. A Proposal contains ordered ProposalItems and may have one active Approval record. An Operation refers to an approved proposal and contains ordered OperationItems. A QuotaReservation belongs to a workflow and records costs for quota buckets. MetadataCache entries record their source, visibility and expiry. Credential references point to the operating-system store; raw tokens are not stored in business tables.

### B3 Playlist State Model

A proposal moves from DRAFT to PREVIEWED and then to APPROVED, REJECTED or EXPIRED. Editing a preview creates a new version. Execution moves through CREATING and POPULATING to COMPLETED, PARTIAL, FAILED or RECONCILIATION_REQUIRED. Repeated status requests shall return the saved operation state. A retry shall not duplicate successful inserts.

### B4 Requirement Traceability

| Requirement | Work package | Evidence / skill |
| --- | --- | --- |
| FR-1 | W05 video discovery | AT-01; video-to-playlist; similarity notes. |
| FR-2 | W06 channel discovery | AT-02; local-check; channel sampling. |
| FR-3 | W07 recommendations | AT-03; local-check; library scope. |
| FR-4 | W08 analysis | AT-04; video-to-playlist; timestamp notes. |
| FR-5 | W09 proposals and writes | AT-05; video-to-playlist; consent notes. |
| SUP-AUTH / NFR-SEC | W03 authorization | AT-06 and security tests; OAuth notes. |
| SUP-QUOTA | W04 quota and provider | AT-07; local-check; quota notes. |
| SK-01 to SK-05 | W10 skills and brain | Skill evaluations; cited distilled notes. |
| SE / SB / TQ | W01, W02, W11, W12 | Repository, stage reviews and CI evidence. |

## Appendix C: To Be Determined List

| ID | Decision / status | Owner or action |
| --- | --- | --- |
| TBD-01 | Team names, faculty and institution. Team names are included on the cover; faculty and institution details were not supplied. | Project lead to confirm if required. |
| TBD-02 | Submission dates and weekly capacity. The SRS uses the stated three-week staged plan. | Project lead to confirm dates. |
| TBD-03 | Target MCP client and pinned SDK versions. Proposed transport is local stdio; compatibility must be demonstrated with one client. | Integration owner, Stage 2. |
| TBD-04 | Permitted live similarity and derived analysis under current YouTube policy. Use synthetic fixtures until the policy question is resolved. | Project lead with faculty and provider-policy review before live derived features. |
| TBD-05 | Google project quota configuration, OAuth consent and demonstration account. | Integration owner before live integration. |
| TBD-06 | Acceptance thresholds and ranking evaluation dataset. Numerical targets in this SRS are proposed, not measured. | QA owner, Stage 1. |
| TBD-07 | Exact timestamp basis for period comparisons. | Analysis owner, Stage 2. |

