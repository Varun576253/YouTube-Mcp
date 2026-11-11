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
