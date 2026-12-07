# Defects and regression record

## December 2026 submission regressions

| ID | Previous behavior | Fix and regression evidence |
| --- | --- | --- |
| DEF-25 | Topic playlist previews used fictional videos; the live provider could never save the approved playlist. | Live previews carry real watch links and preserve YouTube's order. The trusted terminal verifies the bound channel, exact approval, and saved contents. [Mocked live integration cases](../tests/test_provider.py) exercise successful saves, order mismatch, and safe replay. |
| DEF-26 | Top-level skill discovery would silently omit the two Second Brain skills at their rubric paths. | [Repository validation](../scripts/validate_repository.py) requires the five exact paths, and [skill tests](../tests/test_skills.py) inspect nested skill files. |

## Earlier defects

Recorded by Codex (AI), 9 November 2026. The issue links below point to the [historical repository](work_items.md#november-work-item-history). The regression names identify the corresponding tests in this checkout.

| ID | Trigger / previous gap | Severity | Fix | Regression evidence |
|---|---|---|---|---|
| [DEF-01 / #9](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/9) | Unknown duration dropped a record from library denominators | High | Nullable duration; preserve unknown bin; exclude unknowns/streams only at curation | test_unknown_duration_and_live_are_visible_but_not_selected |
| [DEF-02 / #10](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/10) | Channel ranking did not sample source uploads | Medium | Provider uploads contract, bounded five-item source sample, disclosed candidate basis | test_channel_source_sample_and_tie_order; test_uploads_subscriptions_and_playlist_mapping |
| [DEF-03 / #11](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/11) | Concatenated library text let large sources dominate recommendations | Medium | Average independently normalized cosine scores with equal source weights | test_equal_source_weights_and_known_opt_in |
| [DEF-04 / #12](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/12) | Operation replay required a still-valid preview/approval | High | Read owned durable operation first; bind separate operation ID to proposal | test_replay_after_expiry_and_consumed_approval |
| [DEF-05 / #13](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/13) | Approval was not consumed transactionally with operation claim | High | BEGIN IMMEDIATE, recheck digest/expiry/rejection and atomically consume consent | test_second_operation_cannot_reuse_approval; test_rejected_proposal_cannot_write |
| [DEF-06 / #14](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/14) | Local disconnect deleted all profiles' state | High | Delete only selected profile and associated approvals; keep shared quota | test_delete_only_selected_account |
| [DEF-07 / #15](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/15) | OAuth alias was not tied to authenticated YouTube channel; PKCE not explicit | High | Explicit PKCE loopback parameters and channel identity stored in OS vault | test_auth_pkce_scopes_and_channel_binding; test_uploads_subscriptions_and_playlist_mapping |
| [DEF-08 / #16](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/16) | Domain tool results lacked request/cost/provenance contract | Medium | Versioned envelopes, stable sanitized errors and payload-free diagnostics | test_stable_errors_and_redaction; actual test_mcp.py stdio |
| [DEF-09 / #17](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/17) | Upstream quota failure allowed later processes to attempt more requests | High | Persistent daily quota-stop marker; failed dispatch still charged | test_failed_attempt_charged_and_quota_stop_persistent |
| [DEF-10 / #18](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/18) | Earlier skill checks mostly inspected file strings | Medium | Executed product/knowledge/local-check workflows and saved scenario reports | scripts/evaluate_skills.py; docs/evidence/skill_evaluations.json |
| [DEF-11 / #19](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/19) | SDK error context prefixed JSON; structured content sometimes absent | Medium | Client/tests accept JSON text fallback and documented error prefix | test_stdio_injection_rejection_partial_and_replay |
| [DEF-12 / #20](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/20) | Synthetic unknown playlist silently reused unrelated fixture library | Medium | Only explicit fixture ID or playlists created in this process may resolve | test_synthetic_unknown_playlist_and_channel_are_not_invented |
| [DEF-13 / #21](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/21) | Crash left a durable creating intent without a recovery classification | High | Status reads warn and classify stale intents as reconciliation-required; replay makes no calls | test_crash_intent_requires_reconciliation_without_replay |
| [DEF-14 / #23](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/23) | POSIX database initialization chmod changed an existing parent directory | High | Restrict only newly created parent directories; preserve existing parent permissions | test_store_preserves_existing_parent_permissions; test_store_creates_private_new_parent |

Remaining deployment defects/risks are tracked in [deviations](deviations.md) and [completion matrix](completion_matrix.md). No critical live-security defect is dismissed by fixture success; live commits stay blocked.

## Additional local review findings

All four [local review](local_review.md) findings are now addressed in the working tree. The quota-stop and packaging changes present before this task were preserved and reviewed. New remote defect issues and PR updates are **planned, not created/submitted**; the identifiers below are local records, not GitHub numbers. Hosted CI for these uncommitted changes remains pending.

| Local ID | Defect / correction | Regression or inspection evidence | Delivery state |
|---|---|---|---|
| DEF-15 | Already-held reservations bypassed a quota stop recorded by another connection; retain the transactional charge check | `test_existing_reservation_observes_cross_connection_quota_stop`; `test_quota_stop_preserves_zero_dispatch_and_recovers_next_day` | Fixed locally; follow-up issue/PR update planned |
| DEF-16 | Same-name channels merged and overall/period shapes differed; aggregate by channel ID with deterministic separate display labels and API 1.1 records | `test_channel_identity_collisions_consistent_across_periods`; title/empty/split cases; `test_stdio_channel_identity_schema_and_approval_error_codes` | Fixed locally; follow-up issue/PR update planned |
| DEF-17 | Generic combined approval message misclassified stale/consumed consent as expired; explicit codes and atomic scope checks now distinguish failures | `test_precise_approval_failure_codes_and_zero_writes`; `test_atomic_claim_rechecks_with_precise_codes`; typed-code, consent-scope and stdio cases | Fixed locally; follow-up issue/PR update planned |
| DEF-18 | Source package omitted README's project-status entry point; preserve PROJECT_STATUS.md inclusion | Built sdist inspected for PROJECT_STATUS.md and the new contract/error modules | Fixed locally; follow-up issue/PR update planned |

Initial test-first evidence for DEF-16/17: **10 failed, 5 passed** before implementation changes. [Original failing output](evidence/local_review_red.txt) is retained. Current results are in [validation](validation.md); synthetic test consent records do not count as human approval. Requirements, Design, TestingCI and Review human acceptance all remain pending.


Publication follow-up (21 November 2026): the owner authorized delivery of DEF-15..18 through the existing branch/[PR #22](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/22). The earlier uncommitted state is historical. All regressions pass in the fresh 139-test suite; separate defect issues remain planned, and hosted CI/human acceptance are not inferred from local results. See [publication validation](validation.md).


## Local follow-up defects on 21 November 2026

### DEF-19 Local-check can exit without reporting a broken environment

The prior script imported the MCP SDK before it could generate a report. A missing dependency aborted startup; subprocess timeouts or missing executables also escaped the step loop. The revised script imports the SDK inside the smoke step, reports timeout/start failures and continues the remaining checks. Tests run real successful, failing, missing and hung child processes, plus report-continuation and CLI-output cases. Regression: tests/test_local_check.py. No remote issue/PR exists for this local change.

### DEF-20 Validation can overwrite evidence and reuse stale coverage

The prior runner always wrote docs/evidence/validation.json and checked an existing coverage path even after failed tests. The runner now uses exclusive creation of a dated report, skips coverage when the generating tests fail, and leaves schema export to an explicit command. Regression: tests/test_validation_runner.py. Existing historical evidence was retained. No remote issue/PR exists for this local change.

These fixes are locally tested but still need the full locked-environment checks and human review. A failed dependency install is an environment blocker, not evidence that the established server features are unimplemented.

### DEF-21 Generated Codex settings fail for emoji folder names

The client generator used JSON's default surrogate-pair escapes in TOML strings. An emoji in the checkout or state path made Python's TOML parser reject the settings before a client could start the server. The generator now writes those strings as UTF-8, preserving the original paths. Regression: `test_client_toml_preserves_non_bmp_paths` in tests/test_client_configuration.py. It failed before the fix and passes afterward. The resumed tooling subset passes all 12 tests; full locked-environment validation remains blocked by package-download access. No remote issue or PR was created for this local fix.

## Installed laptop follow-up

The initial dependency blocker above is closed by the [final laptop verification](local_verification_20261121.md): 155 tests and all engineering checks pass in ordinary PowerShell. DEF-19 through DEF-24 are delivered in [PR #24](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/24). Earlier local-only delivery statements are historical; separate defect issues remain planned.

| Local ID | Finding and fix | Regression |
|---|---|---|
| DEF-22 | The documented no-isolation editable install required an unlisted `editables` helper. Explicit Hatch `dev-mode-dirs = ["src"]` uses the known source layout without adding a dependency. Installation was reproduced successfully with index access disabled. | tests/test_packaging.py: test_editable_build_needs_no_unlocked_helper; failed before configuration fix |
| DEF-23 | Benchmark execution overwrote historical performance.json. Default filenames are now dated; explicit destinations are supported and existing reports are preserved through exclusive creation. | tests/test_benchmark.py: requested output and existing-evidence cases; both failed before fix |
| DEF-24 | local-check's direct asyncio smoke could hang before the event loop started. A child worker now has a parent-enforced 45-second limit and produces a failed step on timeout. | tests/test_local_check.py: test_stdio_bootstrap_timeout_produces_failed_report; final healthy local-check also passed |

Publication CI also exposed a generic-api-key false positive on the SHA-256 entry for scripts/scan_secrets.py in the verification manifest. The digest was checked against the actual file. The manifest now uses explicit path/sha256 records, preserving all forty original pairs. No scanner rule was disabled or broadly exempted; CI retains redaction and now prints actionable finding locations.
