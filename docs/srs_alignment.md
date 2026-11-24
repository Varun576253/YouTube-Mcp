# Supplied SRS alignment

The user identified the supplied Mega Knight final SRS as the requirement baseline. The maintained [Markdown SRS](software_requirements.md) now transcribes that unchanged Version 1.3 Word document. The older repository version is preserved separately. Existing [completion](completion_matrix.md) and [traceability](traceability.md) matrices contain the detailed FR, NFR, SUP, DATA, BR, SK, SE, SB and TQ identifiers. The seven acceptance-test IDs are made explicit here.

| Acceptance test | Requirement | Existing test entry points | Remaining acceptance limit |
|---|---|---|---|
| AT-01 | FR-1 | test_core.py: test_read_and_similarity, test_rank_and_missing_tags, test_bad_reference; test_regressions.py: test_empty_library_and_no_candidates | Live derived discovery gated; human relevance acceptance pending |
| AT-02 | FR-2 | test_regressions.py: test_channel_source_sample_and_tie_order, test_custom_channel_url_rejected; test_provider.py: test_channel_missing_and_empty_uploads | Bounded candidate-upload design is disclosed; human relevance acceptance pending |
| AT-03 | FR-3 | test_regressions.py: test_equal_source_weights_and_known_opt_in; test_core.py: test_combined_sources_and_duration_bins | Live account-based recommendations gated |
| AT-04 | FR-4 | test_review_fixes.py: test_channel_identity_collisions_consistent_across_periods; test_regressions.py: test_period_half_open_zero_baseline_and_publication | No real snapshot history; never infer like/watch dates |
| AT-05 | FR-5 | test_core.py: test_preview_strict_bounds_and_unknown_language, test_no_approval_no_write, test_success_and_idempotence; test_mcp.py: test_stdio_injection_rejection_partial_and_replay | Automated positive path uses consent doubles; real human approval and live writes pending |
| AT-06 | SUP-AUTH | test_provider.py: test_refresh_success_once_and_persist, test_auth_revocation_purges_only_own_cached_data; test_cli_responses.py: test_auth_pkce_scopes_and_channel_binding | Browser, account, vault and deployment verification pending |
| AT-07 | SUP-QUOTA | test_core.py: test_entire_workflow_rejected_before_api; test_regressions.py: test_concurrent_reservations_cannot_overspend; test_provider.py: test_existing_reservation_observes_cross_connection_quota_stop | Actual Google project allocations still require verification |

The complete 155-test suite, including actual MCP stdio tests, now passes on this laptop in ordinary PowerShell. See [current verification](local_verification_20261121.md). This test result does not close the human or live acceptance limits in the table.

## Decisions updated from the supplied context

The [team roster](team.md) closes the missing-team-information portion of TBD-01; faculty/institution fields remain unconfirmed. The chosen demonstration client for TBD-03 is ChatGPT/Codex on this laptop. A generated configuration is available, but compatibility remains unaccepted until the conversational demonstration runs. The user explicitly retained the live gate for TBD-04. TBD-05 OAuth/project setup and TBD-06 human relevance criteria remain pending. TBD-07 is implemented using explicit publication or playlist-addition dates, with unsupported history reported rather than invented.

No requirement was removed to match the implementation. The documented [deviations](deviations.md), including request timeout and bounded channel evidence, still need actual human design review.
