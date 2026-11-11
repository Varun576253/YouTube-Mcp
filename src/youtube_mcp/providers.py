from __future__ import annotations

import json
from collections.abc import Callable
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Protocol

import httpx
import keyring
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from .models import Video, duration

READ_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
WRITE_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"


class ProviderError(RuntimeError):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code or {
            "quotaExceeded": "QUOTA_EXCEEDED",
            "rateLimitExceeded": "RATE_LIMITED",
            "youtubeSignupRequired": "CHANNEL_REQUIRED",
            "forbidden": "INSUFFICIENT_SCOPE",
            "insufficientPermissions": "INSUFFICIENT_SCOPE",
            "authError": "AUTH_REQUIRED",
            "videoNotFound": "NOT_FOUND_OR_INACCESSIBLE",
            "playlistNotFound": "NOT_FOUND_OR_INACCESSIBLE",
        }.get(message, "PROVIDER_FAILURE")


class Provider(Protocol):
    live: bool
    account: str
    coverage: ContextVar
    meter: Callable
    timeout: Callable

    def videos(self, identifiers: list[str]) -> list[Video]: ...
    def search(self, query: str) -> list[Video]: ...
    def channel(self, kind: str, reference: str) -> dict: ...
    def uploads(self, channel_id: str) -> list[Video]: ...
    def library(self, source: str, playlist_id: str | None = None) -> list[Video]: ...
    def create(self, title: str) -> str: ...
    def insert(self, playlist: str, video: str) -> None: ...


class FakeProvider:
    live = False
    account = "synthetic-account"
    meter = staticmethod(lambda bucket, cost: None)

    def __init__(self):
        self.calls = []
        self.coverage = ContextVar("fixture_coverage", default=None)
        self.created = {}
        self.data = [
            Video(
                id=f"demo{i:07d}",
                title=title,
                description="Synthetic academic fixture",
                channel_id="UC" + str(i % 3) * 22,
                channel_title=f"Demo channel {i % 3}",
                category="27" if i % 2 else "28",
                duration_seconds=length,
                language=lang,
                tags=tags,
                published_at=datetime(2026, 1 + i % 6, 1, tzinfo=UTC),
                added_at=datetime(2026, 6 + i % 4, 1, tzinfo=UTC),
            )
            for i, (title, length, lang, tags) in enumerate(
                [
                    ("Python functions tutorial", 300, "en", ["python", "coding"]),
                    ("Python data structures", 600, "en", ["python", "coding"]),
                    ("Software testing basics", 450, "en", ["testing"]),
                    ("Python testing tutorial", 240, "en", ["python", "testing"]),
                    ("Music theory", 900, "en", ["music"]),
                    ("Python advanced", 1200, None, []),
                    ("Python Hindi lesson", 350, "hi", ["python"]),
                    ("API design and testing", 400, "en", ["api", "testing"]),
                ]
            )
        ]

    def videos(self, identifiers):
        self.meter("general_units", 1)
        self.calls.append("videos")
        return [v for v in self.data if v.id in identifiers]

    def search(self, query):
        self.meter("search_calls", 2)
        self.meter("general_units", 2)
        self.calls.append("search")
        self.coverage.set(
            {
                **(self.coverage.get() or {}),
                "search": {
                    "pages": 2,
                    "items": len(self.data),
                    "truncated": False,
                    "excluded_records": 0,
                    "basis": "synthetic fixture",
                },
            }
        )
        return list(self.data)

    def channel(self, kind, reference):
        self.meter("general_units", 1)
        self.calls.append("channel")
        if (kind == "forHandle" and reference != "@demo") or (
            kind == "id" and reference not in {v.channel_id for v in self.data}
        ):
            raise ProviderError("Channel unavailable", "NOT_FOUND_OR_INACCESSIBLE")
        identifier = reference if kind == "id" else self.data[0].channel_id
        return {"id": identifier, "title": "Demo channel", "description": "Python coding tutorials"}

    def uploads(self, channel_id):
        self.meter("general_units", 3)
        self.calls.append("uploads")
        return [v for v in self.data if v.channel_id == channel_id][:5]

    def library(self, source, playlist_id=None):
        self.meter("general_units", 4)
        self.calls.append(source)
        if source == "playlist" and playlist_id != "PLsynthetic01" and playlist_id not in self.created:
            raise ProviderError("playlistNotFound")
        rows = (
            list(self.created.get(playlist_id, self.data[:4]))
            if source == "playlist"
            else list(self.data[:4])
        )
        self.coverage.set(
            {
                **(self.coverage.get() or {}),
                source: {
                    "pages": 1,
                    "items": len(rows),
                    "analyzed_items": len(rows),
                    "truncated": False,
                    "subscribed_channels": len({v.channel_id for v in rows})
                    if source == "subscriptions"
                    else None,
                    "basis": "synthetic fixture",
                    "excluded_records": 0,
                },
            }
        )
        return rows

    def create(self, title):
        self.meter("general_units", 50)
        self.calls.append("create")
        identifier = "PLsynthetic" + str(len(self.created) + 1).zfill(4)
        self.created[identifier] = []
        return identifier

    def insert(self, playlist, video):
        self.meter("general_units", 50)
        self.calls.append("insert")
        self.created[playlist].extend(v for v in self.data if v.id == video)
