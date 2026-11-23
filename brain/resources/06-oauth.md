---
id: 06-oauth
title: OAuth security
status: distilled
source: https://developers.google.com/identity/protocols/oauth2
reviewed: 2026-11-08
author: Original author unrecorded; maintained by Codex (AI)
date: '2026-11-09'
human_review: pending
requirements:
- SUP-AUTH.1
- SUP-AUTH.2
- SUP-AUTH.3
---

# OAuth security

## Insight and decision
Readonly first, incremental force-ssl for writes, OS keyring. External Testing refresh-token expiry may be seven days; reauthorize safely.

## Limit
Scoped local-baseline decision; verify mutable provider rules before live release.

## Connections

[[12-workflow]] and [[04-policy]]. Requirement and planned issue/PR mappings: [traceability](../../docs/traceability.md). Human review remains pending.
