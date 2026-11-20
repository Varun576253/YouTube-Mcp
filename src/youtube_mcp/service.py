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
    def __init__(self, provider: Provider | None = None, store: Store | None = None):
        self.provider = provider or FakeProvider()
        self.store = store or Store()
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
    def propose_playlist(self, constraints: Constraints, title="Learning playlist"):
        self.derived()
        if not 1 <= len(title) <= 150:
            raise ValueError("title must contain 1..150 characters")
        if constraints.min_total_seconds > constraints.total_seconds:
            raise ValueError("Minimum fill exceeds upper bound")
        # Reserve the full read + potential writes before first call; no surprise later quota requirement.
        self.reserve(general=4 + 50 * (1 + constraints.max_items), search=2)
        query = constraints.topic
        if constraints.seed_reference:
            seed = self.provider.videos([video_id(constraints.seed_reference)])
            if not seed:
                raise ValueError("Seed video unavailable")
            query = query or seed[0].document()
        candidates = self.provider.search(query)[:100]
        candidates = list({v.id: v for v in candidates}.values())
        chosen, total = [], 0
        for row in rank(query, candidates):
            v = row["video"]
            if (
                row["score"] <= 0
                or v["duration_seconds"] is None
                or v["duration_seconds"] > constraints.max_video_seconds
                or v["live_status"] != "none"
            ):
                continue
            if constraints.language and v["language"] != constraints.language:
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
            "provider_mode": "live" if self.provider.live else "synthetic",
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
                "selection": "greedy by relevance; not globally optimal",
                "language_basis": "declared metadata only",
                "underfill_reason": "bounded eligible candidates, relevance order and hard limits",
            },
        }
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
