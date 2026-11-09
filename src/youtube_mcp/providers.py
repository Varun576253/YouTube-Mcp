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
