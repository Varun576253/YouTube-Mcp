---
id: 09-timestamps
title: Date integrity
status: distilled
source: https://developers.google.com/youtube/v3/docs/playlistItems
reviewed: 2026-11-08
author: Original author unrecorded; maintained by Codex (AI)
date: '2026-11-09'
human_review: pending
requirements:
- FR-4.2
- FR-4.3
---

# Date integrity

## Insight and decision
Use actual playlist-added timestamps. Video publication is not like/watch time; likes lack reliable liked-at dates.

## Limit
Scoped local-baseline decision; verify mutable provider rules before live release.

## Connections

[[12-workflow]] and [[04-policy]]. Requirement and planned issue/PR mappings: [traceability](../../docs/traceability.md). Human review remains pending.

## Identity and period consistency - 2026-11-09

Count distinct videos by stable channel ID, not a mutable/nonunique channel title. Overall and dated-period outputs use identical channel_id/channel_title/video_count records. Keep a deterministic display label across the sample and all periods: the lexicographically smallest available nonempty title; do not represent this as the newest metadata. Empty/unknown-date periods remain explicit rather than inventing history. Same-name and renamed-channel fixtures reproduce the old defect; the stdio client now validates the actual schema. [Review evidence](../../docs/local_review.md). Human acceptance remains pending.
