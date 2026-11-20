---
id: 07-approval
title: Human approval
status: distilled
source: https://modelcontextprotocol.io/specification/2025-06-18/client/elicitation
reviewed: 2026-11-08
author: Original author unrecorded; maintained by Codex (AI)
date: '2026-11-09'
human_review: pending
requirements:
- FR-5.5
- NFR-SAFE01
---

# Human approval

## Insight and decision
LLM confirmation is insufficient. Require frozen hash/account/expiry approval in isolated trusted human terminal; expose no approval tool.

## Limit
Scoped local-baseline decision; verify mutable provider rules before live release.

## Connections

[[12-workflow]] and [[04-policy]]. Requirement and planned issue/PR mappings: [traceability](../../docs/traceability.md). Human review remains pending.

## Local review refinement - 2026-11-09

Approval failure classification is part of the server contract. Expiry is PROPOSAL_EXPIRED; changed proposal/consent hashes or approved metadata are STALE_PROPOSAL; account or provider-mode differences are ACCOUNT_MISMATCH. Missing/rejected/consumed consent is APPROVAL_REQUIRED. Explicit domain errors carry codes independently of wording; an atomic claim repeats scope/expiry/digest/consumption checks. Known owned operation IDs still return their ledger state without replay even after preview expiry. Test consent records are synthetic doubles, not human approval. See [local review](../../docs/local_review.md), [API 1.1](../../docs/api.md) and the pending human gate decisions.
