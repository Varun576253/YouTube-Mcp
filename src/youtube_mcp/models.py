from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime
from urllib.parse import parse_qs, urlparse

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class Video(BaseModel):
    id: str
    title: str
    description: str = ""
    channel_id: str
    channel_title: str
    category: str = "unknown"
    duration_seconds: int | None = Field(default=None, gt=0)
    language: str | None = None
    tags: list[str] = Field(default_factory=list)
    published_at: datetime | None = None
    added_at: datetime | None = None
    live_status: str = "none"

    @computed_field
    @property
    def url(self) -> str:
        return "https://www.youtube.com/watch?v=" + self.id

    def document(self):
        return " ".join(
            [
                self.title,
                self.description,
                *self.tags,
                f"category_{self.category}" if self.category != "unknown" else "",
            ]
        )


class Constraints(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    topic: str = Field(default="", max_length=200)
    seed_reference: str | None = Field(default=None, max_length=1000)
    total_seconds: int = Field(gt=0, le=86400, strict=True)
    max_video_seconds: int = Field(gt=0, le=86400, strict=True)
    language: str | None = Field(default=None, pattern=r"^[a-z]{2,3}$")
    max_items: int = Field(default=20, ge=1, le=20, strict=True)
    min_total_seconds: int = Field(default=0, ge=0, le=86400, strict=True)

    @model_validator(mode="after")
    def require_topic_or_seed(self):
        if not self.topic and not self.seed_reference:
            raise ValueError("Provide a topic or seed_reference")
        if self.seed_reference:
            video_id(self.seed_reference)
        return self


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


def duration(value: str) -> int:
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value)
    if not match:
        raise ValueError("Invalid ISO 8601 duration")
    seconds = sum(int(n or 0) * factor for n, factor in zip(match.groups(), [86400, 3600, 60, 1]))
    if not seconds:
        raise ValueError("Unavailable/zero duration")
    return seconds


def rank(query: str, videos: list[Video]) -> list[dict]:
    videos = list({v.id: v for v in videos}.values())
    docs = [Counter(re.findall(r"\w+", text.lower())) for text in [query, *[v.document() for v in videos]]]
    df = Counter(word for doc in docs for word in doc)
    vectors = [
        {w: count * (1 + math.log((len(docs) + 1) / (df[w] + 1))) for w, count in doc.items()} for doc in docs
    ]

    def cosine(a, b):
        norm = math.sqrt(sum(x * x for x in a.values()) * sum(x * x for x in b.values()))
        return sum(x * b.get(w, 0) for w, x in a.items()) / norm if norm else 0.0

    return sorted(
        [
            {
                "video": v.model_dump(mode="json"),
                "score": round(cosine(vectors[0], vec), 6),
                "reason": "Local TF-IDF cosine over title, description, tags and category tokens",
                "shared_terms": sorted(set(docs[0]) & set(vec))[:12],
                "provenance": "normalized provider metadata; not YouTube recommendations",
            }
            for v, vec in zip(videos, vectors[1:])
        ],
        key=lambda x: (-x["score"], x["video"]["id"]),
    )
