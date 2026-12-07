# Stage-review evidence

The current submission notes are in the vault: [Stage 2 design review](../brain/projects/youtube-mcp/stage-2-design-review.md) and [Stage 3 testing review](../brain/projects/youtube-mcp/stage-3-testing-review.md). The [testing report](testing.md) links the current execution evidence. The records below describe earlier verification.

## Current verification on 21 November 2026

The main revision `20bafcbec52822ae807c7a609c4338646eff2e72` is merged. [Hosted run 44899467257](https://github.com/Varun576253/youtube-video-intelligence-mcp/actions/runs/44899467257) passed all required steps with 139 tests, 97.39% line coverage and eight skill scenarios. [Current laptop verification](local_verification_20261121.md) records 155 passing tests, 97.29% line coverage, all nine engineering checks, a passing scripted MCP demo and ten passing skill scenarios in ordinary PowerShell. These follow-up changes are published in [PR #24](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/24); the baseline hosted run covers the earlier main revision. Current follow-up CI is shown on the PR. The [supplied team roster](team.md) and [final SRS alignment](srs_alignment.md) now apply. All human stage decisions and live gates remain pending. Earlier entries below are historical and do not describe the current merge or CI status.

## Historical records and detailed evidence

Prepared by Codex (AI), 2026-11-09. This is an engineering self-review and evidence bundle, not a human review or gate approval. All four gates require real human review and hosted CI. No submission, PR merge or release tag has occurred.

| Stage | Reviewable local evidence | Worked | Failed / unresolved | Next human/CI action |
|---|---|---|---|---|
| Requirements | Original PDFs, intact SRS/full plan, initial gap checklist, 13 distilled notes, executed ingest and query | Mandatory scope preserved; policy conflict explicit | No assigned team roster, accepted ranking labels or institutional dates | Real project lead assigns contributors; reviewer accepts/revises SRS; run PR CI |
| Design | Architecture diagrams, ADRs 001..005, provider and MCP schemas, trust-boundary guide, executed refine duplicate/link cases | Bounded provider boundary and frozen approvals are reviewable | Trusted deployment isolation and live policy permission absent | Human architecture/security review plus CI; verify Windows ACL/vault separation |
| TestingCI | Unit/provider/stdio tests, coverage gate, defect regressions, executed five-skill reports, validation and performance records | Real protocol tests expose contract errors and partial-write behavior | Hosted Linux CI not executed here; local gitleaks passed; browser OAuth untested | Run protected PR CI; inspect scenario transcripts and coverage; accept defect disposition |
| Review | Demo runbook, client JSON, traceability, knowledge-query citations, release notes | Fixture FR1..5 and product workflow can be repeated | No conversational desktop-host demo, authorized live test, human stage sign-off, release tag | Human demonstrates in chosen host; resolve external blockers before live release |

Skills must be reevaluated before each actual stage submission. Current execution is one dated local evaluation set; it is not evidence that four historical stage submissions took place. Structural skill validation is separate from behavioral evaluation. The product harness uses synthetic consent doubles; no human approval is fabricated.

Actual contributors to this session: Codex (AI), local code/tests/documentation/knowledge maintenance. Original work existed before this session; its author and review history are unrecorded. The workspace user's name is not treated as an assigned team contribution. The project lead must add real people and real commit/review history. Proposed roles A/B/C/D in the plan remain unassigned.


2026-11-09 follow-up: local Ubuntu validation passed all 112 tests and required checks. GitHub account Varun576253 selected by the user; no matching project repository was present. Hosted CI/remote history remain pending repository creation. Human sign-off remains pending.


2026-11-09 GitHub delivery: private repository [youtube-video-intelligence-mcp](https://github.com/Varun576253/youtube-video-intelligence-mcp), implementation [PR #22](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/22), work items #1..8 and defect issues #9..21 are now real. [Hosted offline CI](https://github.com/Varun576253/youtube-video-intelligence-mcp/actions/runs/42517272930) passed: 112 tests, coverage thresholds, build/lint/format, knowledge/skill checks and gitleaks. This supersedes earlier pending-remote/CI statements; all human stage approvals and live deployment gates remain pending. No merge or release tag was performed.


2026-11-09 follow-up inspection: Codex found and fixed DEF-14/#23 (existing POSIX directory permissions), then reran all checks on Windows and Linux: 114 tests passed on each. A complete stdio demo transcript is recorded without creating consent or writing any account data. [Human review checklist](review_handoff.md) remains unsigned; [provider clarification draft](live_release_handoff.md) is unsent. Conversational desktop-host demonstration, actual human stage review, isolated OAuth/live verification and provider permission remain pending.
