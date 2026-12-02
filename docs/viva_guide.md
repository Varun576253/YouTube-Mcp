# Mega Knight viva guide

## Describe the project

We built a local MCP server that lets a conversational AI discover and analyze YouTube metadata and prepare constrained learning playlists. The AI understands the request; our server validates inputs, ranks candidates, checks duration and language limits, tracks quota and enforces human approval. A provider interface separates the algorithms from YouTube, so tests use deterministic fixtures. The official API adapter is implemented and mock tested. Full live use is still gated by the SRS's unresolved provider-policy and deployment conditions.

## Follow the code

| File under src/youtube_mcp | Responsibility |
|---|---|
| server.py | Registers eight MCP tools and four resource URI forms, validates input schemas |
| responses.py and contracts.py | API 1.1 envelopes, stable errors, quota/provenance and redacted audit logs |
| models.py | Typed video/constraint models, identifier and ISO-duration parsing, TF-IDF cosine ranking |
| service.py | FR-1 through FR-5, source combination, analytics, proposal selection and execution rules |
| providers.py | Provider protocol, synthetic data and official YouTube HTTP adapter |
| store.py | Three SQLite tables: state, quota_usage and reservations; atomic operations and expiry |
| cli.py | Trusted human approval/rejection, OAuth authorization and local data deletion |

Read the files in that order, then follow one test from request to result. No separate frontend, microservices cluster, GPU or trained language model is needed by the server.

## How the five features work

**Similar videos:** parse the seed ID, reserve quota, fetch metadata and up to 100 candidates, exclude the seed, rank candidate metadata and return the requested number. The result includes shared terms and an explanation. It is our ranking, not YouTube's recommendation algorithm.

**Similar channels:** resolve the source channel, sample up to five uploads and search for bounded candidate videos. Group candidate videos by channel ID and average their relevance scores. The implementation compares observed upload metadata; it does not fetch a complete candidate channel history or prove teaching quality.

**Recommendations:** read the selected likes/subscriptions/playlist sources, deduplicate seed video IDs and remember their sources. Rank candidates against each source's text, then average source scores using equal source weights. Known videos are excluded unless `include_known` is set. Subscription analysis uses sampled uploads, not watch history.

**Analysis:** count videos per stable channel ID and category; calculate duration statistics and bins. Use explicit playlist-addition or publication dates for trends and comparisons. Periods use `[start,end)` boundaries. Missing dates remain unknown, zero-baseline percentage change is null, and absent snapshots produce `insufficient_history`.

**Playlist creation:** validate structured constraints; rank candidates; greedily add eligible unique videos while the total and item limits hold. Save an exact preview. Later verify the account, mode, hash, expiry, approval, metadata and reserved write budget before claiming an operation and writing the approved order. A timeout records progress for reconciliation; it does not blindly repeat writes.

## Explain TF-IDF and cosine similarity

The tokenizer extracts lowercase words and counts them. A video's document joins its title, description, tags and category token. The query and candidate documents form the corpus for this small local comparison.

For a word w, the implementation uses raw term count multiplied by `1 + log((N + 1) / (df(w) + 1))`, where N is the number of query-plus-candidate documents and df is how many contain the word. Common words get less distinguishing weight than rare words. Cosine similarity is the dot product divided by the product of vector lengths. An empty vector scores zero; ties are sorted by video ID.

The advantage is that this method is small, deterministic and explainable. It does not understand synonyms, spoken content or educational quality. Those limitations are why human relevance evaluation remains a separate acceptance task.

## Explain the playlist algorithm

It uses greedy selection in relevance order. For each candidate it checks known positive duration, finalized stream status, strict declared language when requested, per-video duration, remaining total time and item count. It never relaxes a hard constraint to fill time.

A 7200-second request is an upper bound. The fixture example selects 1140 seconds and reports 6060 seconds unused. Greedy selection is easy to explain but does not guarantee the best possible time fill. An explicit minimum-fill constraint can therefore fail. No optimal knapsack claim is made.

## Explain the safeguards

| Question | Answer tied to implementation |
|---|---|
| Why can the model not send `confirmed=true`? | No such input or approval MCP tool exists. Consent comes from the separate trusted CLI and binds the exact preview |
| Why hash the preview? | SHA-256 detects changes to approved content; the record also binds account, mode and expiry. A hash is not encryption or proof of who clicked |
| Why SQLite transactions? | `BEGIN IMMEDIATE` makes quota reservation and approval consumption atomic across connections. The process also uses an RLock |
| What if two calls use the approval? | Its transactional consumed state prevents a second operation. A known operation ID returns saved state rather than replaying writes |
| What if an insert times out? | Record the attempted item and known inserted items as `needs_reconciliation`; the operator inspects the account before a new attempt |
| Why reserve quota before fetching? | An over-budget workflow fails before provider calls. Charge dispatched attempts and release unused capacity |
| Is quota authoritative? | It is a local estimate; other apps may consume the same Google project's quota |
| Where are tokens? | In the supported OS credential vault, outside tool output and SQLite business records |
| Does a prompt injection in a title approve a write? | Remote text remains data; it cannot change the approval record or structured constraints |
| What is still required for a trusted deployment? | Prevent model-accessible shell/filesystem tools from editing the approval runtime, ledger and credentials |

## Explain the engineering evidence

Unit tests check algorithms and constraints. Integration tests use HTTP mocks and actual storage. End-to-end tests use the official MCP stdio client for FR-1 through FR-5. CI runs without live credentials. The baseline main commit `20bafcbec52822ae807c7a609c4338646eff2e72` passed 139 tests and 97.39% line coverage on hosted Linux; that evidence applies to that revision.

The local follow-up adds tests for unusable setups, timed-out checks, preserving evidence and generating correct synthetic client settings. The installed laptop now passes all 155 tests, 97.29% line coverage, the scripted SDK demo and all ten skill scenarios; see [laptop evidence](local_verification_20261121.md). A synthetic test success, an AI self-review, a PR merge and real human acceptance are four different kinds of evidence.

## Walk one requirement through the project

Use FR-5.5: read [the approval note](../brain/resources/07-approval.md), the [decision record](adr/005.md), `Service.create_playlist`, `Store.claim_operation`, the negative/replay tests and [traceability](traceability.md). Explain why an altered or expired preview gets no write. Then show the genuine issue and PR links already recorded in the matrix; do not claim the current local follow-up has a submitted PR.

The five skills are reusable procedures, not replacements for application logic: video-to-playlist, local-check, brain-ingest, brain-refine and brain-query. The Second Brain uses PARA folders, linked distilled notes and an AI-session log. Team-authored notes and human reviews must be real contributions.

## Be precise about limits

There is no watch history, inferred watch time, arbitrary transcript download, semantic video summary, guaranteed two-hour fill or live completion claim. Fixture playlists live inside the synthetic provider process; the durable operation ledger survives restarts, but the fake remote playlist contents do not. Human acceptance, ranking labels, isolated OAuth/live checks and provider permission remain pending.
