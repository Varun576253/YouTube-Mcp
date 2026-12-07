from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from collections import Counter
from contextvars import ContextVar
from datetime import UTC, datetime
from functools import wraps
from statistics import median

from .errors import DomainError
from .models import Constraints, channel_ref, rank, video_id
from .providers import FakeProvider, Provider
from .store import Store


def budgeted(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        token = self.reservation.set(None)
        self.provider.coverage.set({})
        deadline_token = self.deadline.set(
            time.monotonic() + (60 if method.__name__ == "create_playlist" else 30)
        )
        try:
            return method(self, *args, **kwargs)
        finally:
            reservation = self.reservation.get()
            if reservation:
                self.store.release(reservation)
            self.reservation.reset(token)
            self.deadline.reset(deadline_token)

    return wrapper


class Service:
    def __init__(
        self, provider: Provider | None = None, store: Store | None = None, *, allow_live_writes=False
    ):
        self.provider = provider or FakeProvider()
        self.store = store or Store()
        self.allow_live_writes = allow_live_writes
        self.limits = {
            "search_calls": int(os.getenv("YOUTUBE_MCP_SEARCH_LIMIT", "100")),
            "general_units": int(os.getenv("YOUTUBE_MCP_GENERAL_LIMIT", "10000")),
        }
        self.deadline = ContextVar("workflow_deadline", default=float("inf"))
        self.provider.timeout = lambda: max(0.001, min(30, self.deadline.get() - time.monotonic()))
        self.reservation = ContextVar("quota_reservation", default=None)
        self.usage = ContextVar("request_usage", default=None)
        self.provider.meter = self.charge
        self.provider.quota_exhausted = self.store.block_quota
        self.provider.authorization_failed = lambda: self.store.delete_user_data(self.provider.account)
        self.cost_version = os.getenv("YOUTUBE_MCP_COST_VERSION", "youtube-2026-11-08")
        self.cost_map = {"read_unit": 1, "search_call": 1, "write_unit": 50}
        self.cost_map.update(json.loads(os.getenv("YOUTUBE_MCP_COST_MAP", "{}")))
        if set(self.cost_map) != {"read_unit", "search_call", "write_unit"} or any(
            type(v) is not int or v <= 0 for v in self.cost_map.values()
        ):
            raise ValueError("Quota costs must be positive integers")

    def derived(self):
        if self.provider.live:
            raise ValueError(
                "LIVE derived analytics gated: resolve developer policy III.E.4.h before release"
            )

    def reserve(self, general=0, search=0):
        factor = max(self.cost_map["read_unit"], (self.cost_map["write_unit"] + 49) // 50)
        self.reservation.set(
            self.store.reserve(
                {"general_units": general * factor, "search_calls": search * self.cost_map["search_call"]},
                self.limits,
            )
        )

    def charge(self, bucket, cost):
        if time.monotonic() >= self.deadline.get():
            raise TimeoutError("Workflow deadline exceeded before provider call")
        if bucket == "search_calls":
            cost *= self.cost_map["search_call"]
        else:
            cost = (
                cost // 50 * self.cost_map["write_unit"] if cost >= 50 else cost * self.cost_map["read_unit"]
            )
        self.store.charge(self.reservation.get(), bucket, cost)
        usage = self.usage.get()
        if usage is not None:
            usage[bucket] = usage.get(bucket, 0) + cost

    @budgeted
    def get_video(self, reference):
        identifier = video_id(reference)
        key = f"{self.provider.live}:{self.provider.account}:video:{identifier}"
        cached = self.store.cached(key)
        if cached:
            return {**cached, "cache": "hit"}
        self.reserve(general=1)
        videos = self.provider.videos([identifier])
        if not videos:
            raise ValueError("Video unavailable, private, deleted, or invalid")
        v = videos[0]
        output = {
            "video": v.model_dump(mode="json"),
            "summary_basis": "metadata-based fallback; captions are not fetched",
            "summary": v.title + ": " + v.description[:500],
            "fetched_at": time.time(),
            "expires_at": time.time() + 86400,
            "provenance": "official API v3" if self.provider.live else "synthetic fixture",
        }
        self.store.put(
            "cache", key, {"account": self.provider.account, "expires": output["expires_at"], "value": output}
        )
        return output

    @budgeted
    def find_similar_videos(self, reference, limit=10):
        self.derived()
        identifier = video_id(reference)
        if not 1 <= limit <= 20:
            raise ValueError("limit must be 1..20")
        self.reserve(general=3, search=2)
        original = self.provider.videos([identifier])
        if not original:
            raise ValueError("Video unavailable")
        candidates = self.provider.search(original[0].title)[:100]
        return rank(original[0].document(), [v for v in candidates if v.id != identifier])[:limit]

    @budgeted
    def find_similar_channels(self, reference, limit=10):
        self.derived()
        kind, ref = channel_ref(reference)
        if not 1 <= limit <= 20:
            raise ValueError("limit must be 1..20")
        self.reserve(general=6, search=2)
        channel = self.provider.channel(kind, ref)
        sample = self.provider.uploads(channel["id"])
        query = (
            channel["title"]
            + " "
            + channel.get("description", "")
            + " "
            + " ".join(v.document() for v in sample)
        )
        ranked = rank(
            query,
            self.provider.search(channel["title"])[:100],
        )
        grouped = {}
        for row in ranked:
            v = row["video"]
            if v["channel_id"] != channel["id"]:
                item = grouped.setdefault(
                    v["channel_id"],
                    {
                        "channel_id": v["channel_id"],
                        "title": v["channel_title"],
                        "score": 0,
                        "sample_size": 0,
                        "url": "https://www.youtube.com/channel/" + v["channel_id"],
                        "source_sample_size": len(sample),
                        "sampling_coverage": "at most 5 source uploads; candidates from at most 100 search videos",
                        "reason": "Mean TF-IDF similarity of observed candidate uploads against source channel text and uploads",
                        "low_evidence": not bool(channel.get("description") or sample),
                    },
                )
                item["score"] += row["score"]
                item["sample_size"] += 1
        for item in grouped.values():
            item["score"] = round(item["score"] / item["sample_size"], 6)
        return sorted(grouped.values(), key=lambda x: (-x["score"], x["channel_id"]))[:limit]

    def _library(self, source, playlist_id):
        if source not in {"likes", "subscriptions", "playlist"}:
            raise ValueError("source must be likes, subscriptions or playlist; watch history is unsupported")
        if source == "playlist" and not re.fullmatch(r"[A-Za-z0-9_-]{10,100}", playlist_id or ""):
            raise ValueError("Valid accessible playlist_id required")
        return source

    def _sources(self, source, playlist_id):
        sources = source if isinstance(source, list) else [source]
        if not sources or len(sources) > 3 or len(set(sources)) != len(sources):
            raise ValueError("Select one to three distinct library sources")
        for selected in sources:
            self._library(selected, playlist_id)
        return sources

    def _combined_library(self, sources, playlist_id):
        merged, provenance, dated = {}, {}, {}
        for selected in sources:
            for video in self.provider.library(selected, playlist_id):
                merged[video.id] = video
                provenance.setdefault(video.id, []).append(selected)
                if selected == "playlist" and video.added_at is not None:
                    dated[video.id] = video.added_at
        return list(merged.values()), provenance, dated

    @budgeted
    def recommend_videos(self, source="likes", playlist_id=None, limit=10, include_known=False):
        self.derived()
        sources = self._sources(source, playlist_id)
        if not 1 <= limit <= 20:
            raise ValueError("limit must be 1..20")
        self.reserve(general=64 * len(sources) + 2, search=2)
        library, _provenance, _ = self._combined_library(sources, playlist_id)
        if not library:
            return []
        ids = {v.id for v in library}
        candidates = [
            v for v in self.provider.search(library[0].title)[:100] if include_known or v.id not in ids
        ]
        # Equal source weights; within each source normalize by a cosine vector.
        by_source = {
            s: rank(" ".join(v.document() for v in library if s in _provenance[v.id]), candidates)
            for s in sources
        }
        combined = {}
        for selected, rows in by_source.items():
            for row in rows:
                item = combined.setdefault(row["video"]["id"], {**row, "score": 0, "source_scores": {}})
                item["source_scores"][selected] = row["score"]
                item["score"] += row["score"] / len(sources)
        rows = sorted(combined.values(), key=lambda r: (-r["score"], r["video"]["id"]))[:limit]
        for row in rows:
            row["library_provenance"] = {
                "sources": sources,
                "unique_seed_videos": len(library),
                "bounded_sample": True,
                "coverage": {s: (self.provider.coverage.get() or {}).get(s, {}) for s in sources},
                "weights": {s: 1 / len(sources) for s in sources},
            }
        return rows

    @budgeted
    def analyze_library(
        self, source="likes", playlist_id=None, split_at=None, time_basis="playlist_added", periods=None
    ):
        self.derived()
        sources = self._sources(source, playlist_id)
        split = datetime.fromisoformat(split_at) if split_at else None
        if split and split.tzinfo is None:
            raise ValueError("split_at requires timezone")
        if time_basis not in {"playlist_added", "published", "snapshot"}:
            raise ValueError("Unsupported time_basis; like/watch dates do not exist")
        intervals = []
        if periods:
            if len(periods) != 2 or split:
                raise ValueError("Supply two periods or a split_at, not both")
            for period in periods:
                start, end = datetime.fromisoformat(period["start"]), datetime.fromisoformat(period["end"])
                if not start.tzinfo or not end.tzinfo or start >= end:
                    raise ValueError("Periods require timezone and start < end")
                intervals.append((start, end))
            if intervals[0][1] > intervals[1][0]:
                raise ValueError("Periods must be ordered and nonoverlapping")
        self.reserve(general=64 * len(sources))
        videos, provenance, dated = self._combined_library(sources, playlist_id)
        titles = {
            identifier: min(
                (v.channel_title for v in videos if v.channel_id == identifier and v.channel_title),
                default="",
            )
            for identifier in {v.channel_id for v in videos}
        }

        def channel_counts(sample):
            counts = Counter(v.channel_id for v in sample)
            return [
                {"channel_id": identifier, "channel_title": titles[identifier], "video_count": count}
                for identifier, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
            ]

        known_duration = [v.duration_seconds for v in videos if v.duration_seconds is not None]
        output = {
            "sample_size": len(videos),
            "sources": sources,
            "provenance": provenance,
            "coverage": "bounded sample; at most 100 per likes/playlist, at most 20 subscribed channel feeds with 5 uploads each; not full history",
            "bounded_sample": True,
            "source_coverage": {s: (self.provider.coverage.get() or {}).get(s, {}) for s in sources},
            "subscription_channel_count": (self.provider.coverage.get() or {})
            .get("subscriptions", {})
            .get("subscribed_channels")
            if "subscriptions" in sources
            else None,
            "top_channels": channel_counts(videos),
            "top_categories": Counter(v.category for v in videos).most_common(),
            "mean_duration_seconds": round(sum(known_duration) / len(known_duration), 2)
            if known_duration
            else None,
            "median_duration_seconds": median(known_duration) if known_duration else None,
            "known_duration_count": len(known_duration),
            "duration_bins": {
                "under_5min": sum(d < 300 for d in known_duration),
                "5_to_15min": sum(300 <= d <= 900 for d in known_duration),
                "over_15min": sum(d > 900 for d in known_duration),
                "unknown": len(videos) - len(known_duration),
            },
            "unknown_duration_count_in_accepted_sample": len(videos) - len(known_duration),
            "excluded_unavailable_or_unknown_duration_count": None,
            "sample_semantics": "sampled upload videos per subscribed channel"
            if "subscriptions" in sources
            else "bounded authorized video sample",
            "timestamp_basis": "playlist item added_at only; no inferred like or watch dates",
        }
        if time_basis == "published":
            dated = {v.id: v.published_at for v in videos if v.published_at}
            output["timestamp_basis"] = "video publication; never like/watch time"
        elif time_basis == "snapshot":
            dated = {}
            output["timestamp_basis"] = "snapshot observations unavailable; insufficient history"
        output["trends"] = {
            "status": "available" if dated else "insufficient_history",
            "month_counts_utc": dict(
                sorted(Counter(value.astimezone(UTC).strftime("%Y-%m") for value in dated.values()).items())
            ),
            "basis": output["timestamp_basis"],
            "unknown_dates": len(videos) - len(dated),
        }
        if split:
            known = [v.model_copy(update={"added_at": dated[v.id]}) for v in videos if v.id in dated]
            groups = [[v for v in known if v.added_at < split], [v for v in known if v.added_at >= split]]
            output["period_comparison"] = {
                "status": "available" if known else "insufficient_history",
                "before": sum(v.added_at < split for v in known),
                "on_or_after": sum(v.added_at >= split for v in known),
                "unknown_dates": len(videos) - len(known),
                "top_channels": [channel_counts(group) for group in groups],
            }
        if intervals:
            groups = [
                [v for v in videos if v.id in dated and start <= dated[v.id] < end]
                for start, end in intervals
            ]
            counts = [len(group) for group in groups]
            output["period_comparison"] = {
                "status": "available" if dated else "insufficient_history",
                "intervals": periods,
                "boundaries": "[start,end)",
                "counts": counts,
                "absolute_change": counts[1] - counts[0],
                "percentage_change": (counts[1] - counts[0]) * 100 / counts[0] if counts[0] else None,
                "top_channels": [channel_counts(group) for group in groups],
                "top_categories": [Counter(v.category for v in group).most_common() for group in groups],
                "unknown_dates": len(videos) - len(dated),
                "coverage_warning": "Same bounded retrieval; counts are not population estimates or watch activity",
            }
        return output

    @budgeted
    def propose_playlist(self, constraints: Constraints, title="Learning playlist"):
        if not 1 <= len(title) <= 150:
            raise ValueError("title must contain 1..150 characters")
        if constraints.min_total_seconds > constraints.total_seconds:
            raise ValueError("Minimum fill exceeds upper bound")
        # Reserve the full read + potential writes before first call; no surprise later quota requirement.
        self.reserve(general=4 + 50 * (1 + constraints.max_items), search=2)
        live = self.provider.live
        channel_id = self.provider.verify_identity(self.provider.bound_channel()) if live else None
        query = constraints.topic
        if constraints.seed_reference:
            seed = self.provider.videos([video_id(constraints.seed_reference)])
            if not seed:
                raise ValueError("Seed video unavailable")
            query = query or (seed[0].title if live else seed[0].document())
        candidates = (
            self.provider.search(query, language=constraints.language)
            if live
            else self.provider.search(query)
        )[:100]
        candidates = list({v.id: v for v in candidates}.values())
        # Preserve the official relevance order in live mode. Local similarity scores use fixtures only.
        ordered = (
            (v.model_dump(mode="json") for v in candidates)
            if live
            else (row["video"] for row in rank(query, candidates) if row["score"] > 0)
        )
        chosen, total = [], 0
        for v in ordered:
            if (
                v["duration_seconds"] is None
                or v["duration_seconds"] > constraints.max_video_seconds
                or v["live_status"] != "none"
            ):
                continue
            language = v["language"]
            if live and language:
                language = language.lower().split("-", 1)[0]
            if constraints.language and language != constraints.language:
                continue
            if (
                total + v["duration_seconds"] <= constraints.total_seconds
                and len(chosen) < constraints.max_items
            ):
                chosen.append(v)
                total += v["duration_seconds"]
        if not chosen:
            raise ValueError("No candidates meet constraints")
        if total < constraints.min_total_seconds:
            raise ValueError("Selected candidates cannot meet minimum fill; revise constraints")
        proposal = {
            "id": str(uuid.uuid4()),
            "account": self.provider.account,
            "provider_mode": "live" if live else "synthetic",
            "expires": time.time() + 900,
            "title": title,
            "privacy": "private",
            "constraints": constraints.model_dump(),
            "videos": chosen,
            "total_seconds": total,
            "shortfall_seconds": constraints.total_seconds - total,
            "fetched_at": time.time(),
            "metadata_expires_at": time.time() + 86400,
            "constraint_report": {
                "satisfied": True,
                "selection": (
                    "YouTube Data API relevance order with requested filters"
                    if live
                    else "greedy by relevance; not globally optimal"
                ),
                "language_basis": "declared metadata only",
                "underfill_reason": "bounded eligible candidates, relevance order and hard limits",
            },
        }
        if live:
            proposal["channel_id"] = channel_id
        proposal["hash"] = self.digest(proposal)
        self.store.put("proposal", proposal["id"], proposal)
        return proposal

    @staticmethod
    def digest(proposal):
        return hashlib.sha256(
            json.dumps(
                {k: v for k, v in proposal.items() if k != "hash"}, sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()

    def owned_record(self, kind, identifier):
        record = self.store.get(kind, identifier)
        if kind in {"proposal", "operation"} and (
            record["account"] != self.provider.account
            or record.get("provider_mode") != ("live" if self.provider.live else "synthetic")
        ):
            raise DomainError("ACCOUNT_MISMATCH", "Record belongs to another account or provider mode")
        if kind == "operation" and record.get("status") == "creating":
            record["message"] = (
                "Operation may be active or interrupted. Inspect the account before any new proposal; no automatic replay."
            )
            if time.time() - record.get("started_at", 0) >= 60:
                record["status"] = "needs_reconciliation"
        return record

    @budgeted
    def create_playlist(self, proposal_id, operation_id=None):
        operation_id = operation_id or proposal_id
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", operation_id):
            raise ValueError("Invalid operation identifier")
        try:
            existing = self.owned_record("operation", operation_id)
        except ValueError as error:
            if str(error) != "Unknown record":
                raise
        else:
            if existing.get("proposal_id", existing["id"]) != proposal_id:
                raise ValueError("Operation identifier already bound to another proposal")
            return existing
        proposal = self.owned_record("proposal", proposal_id)
        live = self.provider.live
        if live and not self.allow_live_writes:
            raise DomainError(
                "APPROVAL_REQUIRED", "Review and save the live proposal in the trusted terminal"
            )
        try:
            approval = self.store.get("approval", proposal_id)
        except ValueError:
            raise DomainError("APPROVAL_REQUIRED", "Approval required for this exact proposal") from None
        if time.time() >= proposal["expires"]:
            raise DomainError("PROPOSAL_EXPIRED", "Proposal expired; generate a fresh preview")
        if self.digest(proposal) != proposal.get("hash") or approval.get("hash") != proposal.get("hash"):
            raise DomainError("STALE_PROPOSAL", "Proposal or approval hash changed; generate a fresh preview")
        self.reserve(general=(3 if live else 2) + 50 * (1 + len(proposal["videos"])))
        if live:
            self.provider.prepare_playlist_write(proposal["channel_id"])
        refreshed = self.provider.videos([v["id"] for v in proposal["videos"]])
        current = {v.id: v.model_dump(mode="json") for v in refreshed}
        if any(current.get(v["id"]) != v for v in proposal["videos"]):
            raise DomainError(
                "STALE_PROPOSAL", "Video metadata/access changed; generate and approve a new preview"
            )
        operation = {
            "id": operation_id,
            "proposal_id": proposal_id,
            "account": self.provider.account,
            "provider_mode": "live" if live else "synthetic",
            "status": "creating",
            "playlist_id": None,
            "inserted": [],
            "attempted_video": None,
            "pending_video_ids": [v["id"] for v in proposal["videos"]],
            "failed_or_ambiguous_video_ids": [],
            "playlist_url": None,
            "synthetic_reference": None,
            "started_at": time.time(),
        }
        if live:
            operation["channel_id"] = proposal["channel_id"]
        # Claim proposal atomically across MCP processes before any write.
        self.store.claim_operation(proposal_id, operation, proposal["hash"])
        try:
            operation["playlist_id"] = self.provider.create(proposal["title"])
            if live:
                operation["playlist_url"] = (
                    "https://www.youtube.com/playlist?list=" + operation["playlist_id"]
                )
            else:
                operation["synthetic_reference"] = "synthetic://playlist/" + operation["playlist_id"]
            self.store.put("operation", operation_id, operation)
            for video in proposal["videos"]:
                if time.time() - operation["started_at"] >= 60:
                    raise TimeoutError("Operation time bound reached")
                operation["attempted_video"] = video["id"]
                self.store.put("operation", operation_id, operation)
                self.provider.insert(operation["playlist_id"], video["id"])
                operation["inserted"].append(video["id"])
                operation["pending_video_ids"].remove(video["id"])
                operation["attempted_video"] = None
                self.store.put("operation", operation_id, operation)
            if live and self.provider.playlist_video_ids(operation["playlist_id"]) != operation["inserted"]:
                raise ValueError("YouTube did not confirm the approved order and contents")
            operation["status"] = "complete"
        except Exception:  # noqa: BLE001 - any uncertain write must stop without retry
            operation["status"] = "needs_reconciliation"
            if operation["attempted_video"]:
                operation["failed_or_ambiguous_video_ids"] = [operation["attempted_video"]]
            operation["message"] = "Partial or ambiguous write. Inspect account manually; no automatic retry."
        self.store.put("operation", operation_id, operation)
        return operation
