# Local engineering review — 2026-11-09

Reviewed by Codex (AI). This is not human stage acceptance. Scope: Python implementation, tests, packaging, CI configuration and local delivery records. Remote PR state, branch protection, live credentials and provider policy were not independently verified in this review.

## Findings

- **P1, fixed locally — existing reservations bypassed the shared quota stop.** `Store.reserve` checked the stop marker but `Store.charge` did not. Two connections could reserve, record exhaustion in one, and continue dispatching in the other. Added the check within the charge transaction. Regression `test_existing_reservation_observes_cross_connection_quota_stop` failed before the fix and passes after it. Requests already dispatched cannot be cancelled by this check.
- **P2, fixed locally in follow-up — distinct channels with identical titles merged in analysis.** The original reproduction returned one channel entry with count four for three IDs. Regression tests reproduced the collision and inconsistent period shapes before the fix. Overall, interval and split outputs now use stable-ID records with separate titles/counts; deterministic title selection and a typed SDK output schema are documented in API 1.1. Actual stdio client tests consume and validate the schema.
- **P2, fixed locally in follow-up — stale approval reported as expired.** The original combined exception matched “expired” before “changed.” New regressions reproduced incorrect stale/consumed codes before the fix. Explicit domain errors now distinguish expiry, stale hashes/content/metadata, ownership/mode mismatch and unavailable consent, including transactional claim rechecks. Zero-write and existing replay protections remain tested. The atomic claim also independently checks operation/explicit-consent ownership.
- **P3, fixed locally — source distribution omitted the README's entry point.** Added `PROJECT_STATUS.md` to the sdist manifest.

## Acceptance work still required

The local records explicitly leave human review at Requirements, Design, TestingCI and Review pending. Assign actual reviewers and record their findings against the reviewed commit, with CI for that revision. Do not reuse earlier hosted CI as evidence for these uncommitted changes.

Ranking relevance still needs human labels and acceptance criteria. The conversational host demonstration and genuine human approval demonstration remain pending in the status record. Before live release, establish isolation of model tools from approval state and credentials, verify real OAuth/channel binding, perform authorized capped reads, and resolve the recorded provider-policy blocker. Live derived workflows and commits remain disabled. No approval, live mutation, remote issue/PR update, commit or release was performed here.

## Validation

Baseline: 114 tests passed; build, Ruff and repository validation passed. Final local results are recorded in the review follow-up in [validation](validation.md). The quota regression adds one test. Packaging was inspected directly. Secret-pattern scanning is limited to its documented patterns and is not a complete security audit.

Follow-up test-first evidence: before changing implementation, `python -m pytest tests/test_review_fixes.py -q` produced **10 failed, 5 passed**, reproducing channel collisions and approval-code failures. After the initial fixes those same 15 cases passed. Additional regression/client cases cover empty/split periods, duplicate-source deduplication, deterministic ordering/title selection, explicit consent scope, quota-stop zero dispatch/day reset, and the actual MCP 1.1 schema. Current full-suite results are recorded separately after execution; no old hosted result applies to these uncommitted changes.

## Traceability

| Requirement | Issue / PR | Test / evidence | Skill / brain |
|---|---|---|---|
| SUP-QUOTA.3 / TQ-6 | Existing issue #6; follow-up defect issue and PR update **planned, not submitted** | `test_existing_reservation_observes_cross_connection_quota_stop` in [regressions](../tests/test_regressions.py) | [local-check](../skills/local-check/SKILL.md), [quota note](../brain/resources/05-quota.md) |
| FR-4 analysis | Follow-up issue / PR **planned, not created** | `test_channel_identity_collisions_consistent_across_periods`, title/empty/split regressions and `test_stdio_channel_identity_schema_and_approval_error_codes` | [video-to-playlist](../skills/video-to-playlist/SKILL.md), [date/identity note](../brain/resources/09-timestamps.md) |
| FR-5 approval errors | Follow-up issue / PR **planned, not created** | `test_precise_approval_failure_codes_and_zero_writes`, `test_atomic_claim_rechecks_with_precise_codes`, typed-code and actual stdio regressions | [video-to-playlist](../skills/video-to-playlist/SKILL.md), [approval note](../brain/resources/07-approval.md) |
| Delivery packaging | Follow-up issue / PR **planned, not created** | Built sdist contains `PROJECT_STATUS.md` | [local-check](../skills/local-check/SKILL.md), [workflow note](../brain/resources/12-workflow.md) |


## Follow-up completion

The requested implementation fixes and the pre-existing quota/packaging fixes pass the six required local commands, 139 full-suite tests and coverage thresholds. New review regressions were recorded failing before the fixes. [Captured command record](evidence/local_review_validation.json) and [validation summary](validation.md) contain actual results. All changes remain uncommitted; new remote issue/PR links are planned only. All four human acceptance gates and live-release blockers remain pending.


## Publication follow-up — 21 November 2026

The owner authorized pushing these engineering changes to the existing implementation branch/[PR #22](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/22), superseding the earlier leave-uncommitted instruction. All six required checks were rerun successfully (139 tests), plus coverage and eight executed skill scenarios; see [validation](validation.md). Separate follow-up defect issues remain planned. The review findings remain AI engineering evidence, not human stage acceptance. No merge, release, credentials or live writes are part of publication.
