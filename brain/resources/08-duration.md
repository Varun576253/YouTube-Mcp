---
id: 08-duration
title: Duration constraints
status: distilled
source: https://developers.google.com/youtube/v3/docs/videos
reviewed: 2026-11-08
author: Original author unrecorded; maintained by Codex (AI)
date: '2026-11-09'
human_review: pending
requirements:
- FR-5.1
- FR-5.2
- FR-5.3
---

# Duration constraints

## Insight and decision
Parse ISO8601 duration, enforce total/per-video bounds, exclude unknown/nonexact strict language, disclose shortfall.

## Limit
Scoped local-baseline decision; verify mutable provider rules before live release.

## Connections

[[12-workflow]] and [[04-policy]]. Requirement and planned issue/PR mappings: [traceability](../../docs/traceability.md). Human review remains pending.
