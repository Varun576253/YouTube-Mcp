# Live release handoff and provider clarification draft

Status: not submitted, not approved. Prepared by Codex (AI), 2026-11-09. No credentials belong in this document or in chat. This packet makes the external decisions reviewable; it cannot grant provider permission or replace human authorization.

This November draft references the [original issue tracker](work_items.md#november-work-item-history). The current approved-playlist workflow is documented in the [laptop runbook](run_on_this_laptop.md#human-approval-and-live-work).

## Provider clarification draft

Recipient: the appropriate YouTube API compliance/support channel selected by the actual project owner. The owner must supply any required project identifiers directly through the official provider interface, not through this repository.

Subject: Clarification of permitted metadata similarity, library analysis and constrained curation

We are developing a local educational YouTube Data API v3 client. The application would use official API metadata only: video/channel titles, descriptions, tags, categories, durations, declared language, accessible uploads, and explicitly authorized likes/subscriptions/playlist items. It does not access watch history, infer like timestamps, scrape YouTube, download videos or extract arbitrary transcripts.

The proposed features calculate local TF-IDF/cosine similarity, combine authorized library signals for recommendations, aggregate distinct-video channel/category counts and duration distributions, and compare periods only where actual source timestamps exist. Playlist proposals enforce duration/language constraints and require exact human approval before any account write. Derived features and live commits currently remain disabled; algorithms are demonstrated with synthetic fixtures.

Please clarify whether these particular uses are permitted under section III.E.4.h, and whether the additional permissions described by section III.L are applicable. If an audit/application is required, please identify the appropriate process and whether semantic similarity/recommendations and the listed library aggregates each require separate permission. We will not treat academic review or general API access as provider authorization for derived features.

Fields for the real owner to complete in the provider interface: organization/contact, actual Cloud project identifier, deployment architecture, privacy/deletion policy and requested metrics/features. These values are intentionally not invented here. Attach the actual provider response and its scope to the release issue before changing any gate.

Sources: [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies), [source-backed policy note](../brain/resources/13-policy-recheck.md), [release issue #8](https://github.com/Varun576253/youtube-video-intelligence-mcp/issues/8).

## Human/operator actions still required

1. Perform and record the real stage review using [review handoff](review_handoff.md). Name the person, commit, evidence inspected and decision. Faculty/TA status is not a prescribed reviewer qualification.
2. Establish an execution boundary in which model tools cannot read or modify the trusted approval runtime, ledger or credential store. The current agent has unrestricted filesystem/shell access, so this boundary is not established by writing an ACL instruction or storing a token in a different folder.
3. Configure the actual Google project/Desktop OAuth client and consent through a trusted human-controlled environment. Never paste the downloaded JSON, tokens, passwords or approval hash responses into an agent chat. Follow [operations](operations.md) for scopes, OS-vault restrictions and reauthorization.
4. Once explicitly authorized and isolated, run the capped basic live-read workflow and record its actual result. It does not validate or enable derived features or writes.
5. Obtain applicable provider permission, then conduct a separately reviewed design/code change before enabling gated live derived behavior or commits. There is no current environment switch that bypasses the live commit gate.
6. For an approved live write demonstration, the real account owner must inspect the exact current proposal and approve it through the isolated trusted terminal. The agent must not perform that action. Verify actual remote results and safe partial-write behavior; do not use fixture consent records as live evidence.

No provider request was sent, OAuth client created, real account authenticated, human approval supplied, live gate removed or release tag created by preparing this packet.
