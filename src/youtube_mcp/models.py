from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime
from urllib.parse import parse_qs, urlparse

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


def video_id(value: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value
    url = urlparse(value)
    if (
        url.scheme != "https"
        or url.username
        or url.password
        or url.port not in (None, 443)
        or url.hostname not in {"youtube.com", "www.youtube.com", "youtu.be"}
    ):
        raise ValueError("Expected YouTube HTTPS URL or 11-character video ID")
    candidate = (
        url.path.strip("/")
        if url.hostname == "youtu.be"
        else (
            parse_qs(url.query).get("v", [""])[0]
            if url.path == "/watch"
            else url.path.removeprefix("/shorts/")
            if url.path.startswith("/shorts/")
            else ""
        )
    )
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate):
        raise ValueError("Invalid video ID")
    return candidate


def channel_ref(value: str) -> tuple[str, str]:
    if value.startswith("https://"):
        url = urlparse(value)
        if (
            url.username
            or url.password
            or url.port not in (None, 443)
            or url.hostname not in {"youtube.com", "www.youtube.com"}
        ):
            raise ValueError("Invalid channel host")
        value = url.path.removeprefix("/channel/").strip("/")
    if re.fullmatch(r"UC[A-Za-z0-9_-]{22}", value):
        return "id", value
    if re.fullmatch(r"@[A-Za-z0-9_.-]{3,30}", value):
        return "forHandle", value
    raise ValueError("Expected channel ID, @handle, or canonical channel URL")
