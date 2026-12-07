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
READ_CREDENTIALS = "youtube-mcp"
WRITE_CREDENTIALS = "youtube-mcp-playlist-write"
CHANNEL_BINDING = "youtube-mcp-identity"


def secure_credential_store():
    """Reject plaintext/unknown keyring backends on reads and refresh writes too."""
    backend = keyring.get_keyring()
    if backend.__class__.__module__ not in {
        "keyring.backends.Windows",
        "keyring.backends.macOS",
        "keyring.backends.SecretService",
    }:
        raise ProviderError("Configure a supported OS credential vault", "AUTH_REQUIRED")
    return backend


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
    def search(self, query: str, *, language: str | None = None) -> list[Video]: ...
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

    def search(self, query, *, language=None):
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


class LiveProvider:
    """Bounded official API v3 adapter. Each read uses at most two pages / 100 candidates."""

    live = True

    def __init__(self, account, transport=None, *, credential_service=READ_CREDENTIALS, credentials=None):
        self.account = account
        self.transport = transport
        self.credential_service = credential_service
        self._credentials = credentials
        self.timeout = lambda: 30
        self.meter = lambda bucket, cost: None
        self.coverage = ContextVar("live_coverage", default=None)
        self.page_info = ContextVar("page_info", default=None)
        self.blocked_quota_day = None
        self.quota_exhausted = lambda: None
        self.authorization_failed = lambda: None

    def _credential_value(self, service):
        try:
            secure_credential_store()
            return keyring.get_password(service, self.account)
        except Exception:  # noqa: BLE001 - OS backend failures contain sensitive details
            raise ProviderError(
                "OS credential store unavailable; configure a supported vault", "AUTH_REQUIRED"
            ) from None

    def bound_channel(self):
        identity = self._credential_value(CHANNEL_BINDING)
        if not identity:
            raise ProviderError("Authorize and bind a YouTube channel in the local terminal", "AUTH_REQUIRED")
        return identity

    def _read_credentials(self):
        raw = self._credential_value(self.credential_service)
        if not raw:
            raise ProviderError("OAuth authorization required; run the local auth CLI", "AUTH_REQUIRED")
        try:
            return Credentials.from_authorized_user_info(json.loads(raw))
        except (ValueError, TypeError, KeyError):
            raise ProviderError(
                "Invalid stored authorization; reauthorize locally", "AUTH_REQUIRED"
            ) from None

    def prepare_playlist_write(self, expected_channel):
        self._credentials = self._read_credentials()
        if self.credential_service != WRITE_CREDENTIALS or not self._credentials.has_scopes([WRITE_SCOPE]):
            raise ProviderError("Incremental write authorization required", "INSUFFICIENT_SCOPE")
        if self.bound_channel() != expected_channel:
            raise ProviderError("The bound channel changed; generate a new preview", "ACCOUNT_MISMATCH")
        self.verify_identity(expected_channel)

    def _request(self, endpoint, params=None, body=None):
        from .store import Store

        if self.blocked_quota_day == Store.day():
            raise ProviderError("quotaExceeded")
        if endpoint not in {"videos", "channels", "search", "subscriptions", "playlistItems", "playlists"}:
            raise ProviderError("Unsupported API operation", "INVALID_INPUT")
        if body is not None and self.credential_service != WRITE_CREDENTIALS:
            raise ProviderError("Incremental write authorization required", "INSUFFICIENT_SCOPE")
        credentials = self._credentials if self._credentials is not None else self._read_credentials()
        if not credentials.valid:
            try:
                credentials.refresh(lambda *a, **kw: Request()(*a, **{**kw, "timeout": self.timeout()}))
                keyring.set_password(self.credential_service, self.account, credentials.to_json())
            except Exception:  # noqa: BLE001 - sanitize third-party credential errors
                self.authorization_failed()
                raise ProviderError("OAuth refresh failed; reauthorize locally", "AUTH_REQUIRED") from None
        if body is not None and not credentials.has_scopes([WRITE_SCOPE]):
            raise ProviderError("Incremental write authorization required", "INSUFFICIENT_SCOPE")
        self.meter("search_calls" if endpoint == "search" else "general_units", 50 if body is not None else 1)
        try:
            with httpx.Client(timeout=self.timeout(), transport=self.transport) as client:
                response = client.request(
                    "POST" if body is not None else "GET",
                    f"https://www.googleapis.com/youtube/v3/{endpoint}",
                    params=params,
                    json=body,
                    headers={"Authorization": f"Bearer {credentials.token}"},
                )
            if response.is_error:
                try:
                    errors = response.json().get("error", {}).get("errors") or [{}]
                    reason = errors[0].get("reason", "apiError")
                except (ValueError, AttributeError, IndexError, TypeError):
                    reason = "apiError"
                allowed = {
                    "quotaExceeded",
                    "youtubeSignupRequired",
                    "rateLimitExceeded",
                    "videoNotFound",
                    "playlistNotFound",
                    "forbidden",
                    "authError",
                    "insufficientPermissions",
                }
                if reason == "quotaExceeded":
                    self.blocked_quota_day = Store.day()
                    self.quota_exhausted()
                if reason == "authError" or response.status_code == 401:
                    self.authorization_failed()
                code = (
                    "AUTH_REQUIRED"
                    if response.status_code == 401
                    else "RATE_LIMITED"
                    if response.status_code == 429
                    else None
                )
                raise ProviderError(reason if reason in allowed else f"HTTP {response.status_code}", code)
            return response.json()
        except (httpx.HTTPError, ValueError):
            raise ProviderError(
                "Transport failure; inspect operation before any write retry",
                "AMBIGUOUS_WRITE" if body is not None else "PROVIDER_FAILURE",
            ) from None

    def _pages(self, endpoint, params):
        items = []
        for page in range(2):
            response = self._request(endpoint, {**params, "maxResults": 50})
            items.extend(response.get("items", []))
            token = response.get("nextPageToken")
            if not token:
                break
            params = {**params, "pageToken": token}
        self.page_info.set({"pages": page + 1, "items": len(items), "truncated": bool(token)})
        return items[:100]

    def videos(self, identifiers):
        items = []
        for start in range(0, min(len(identifiers), 100), 50):
            response = self._request(
                "videos", {"part": "snippet,contentDetails", "id": ",".join(identifiers[start : start + 50])}
            )
            for row in response.get("items", []):
                try:
                    s = row["snippet"]
                    items.append(
                        Video(
                            id=row["id"],
                            title=s["title"],
                            description=s.get("description", ""),
                            channel_id=s["channelId"],
                            channel_title=s["channelTitle"],
                            category=s.get("categoryId", "unknown"),
                            duration_seconds=self._duration(row.get("contentDetails", {}).get("duration")),
                            language=s.get("defaultAudioLanguage", s.get("defaultLanguage")),
                            tags=s.get("tags", []),
                            published_at=s.get("publishedAt"),
                            live_status=s.get("liveBroadcastContent", "none"),
                        )
                    )
                except (ValueError, KeyError):
                    continue
        return items

    @staticmethod
    def _duration(value):
        try:
            return duration(value or "")
        except ValueError:
            return None

    def verify_identity(self, expected=None):
        rows = self._request("channels", {"part": "id", "mine": "true"}).get("items", [])
        if len(rows) != 1:
            raise ProviderError("youtubeSignupRequired")
        identity = rows[0]["id"]
        if expected and identity != expected:
            raise ProviderError(
                "Authenticated channel changed; reauthorize the selected profile", "AUTH_REQUIRED"
            )
        return identity

    def uploads(self, channel_id):
        rows = self._request("channels", {"part": "contentDetails", "id": channel_id}).get("items", [])
        if not rows:
            return []
        upload = rows[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        page = self._request(
            "playlistItems", {"part": "contentDetails", "playlistId": upload, "maxResults": 5}
        )
        return self.videos([x["contentDetails"]["videoId"] for x in page.get("items", [])][:5])

    def search(self, query, *, language=None):
        params = {"part": "snippet", "q": query[:200], "type": "video", "order": "relevance"}
        if language:
            params["relevanceLanguage"] = language
        rows = self._pages("search", params)
        info = self.page_info.get() or {}
        ordered_ids = list(dict.fromkeys(row["id"]["videoId"] for row in rows))
        by_id = {video.id: video for video in self.videos(ordered_ids)}
        videos = [by_id[identifier] for identifier in ordered_ids if identifier in by_id]
        self.coverage.set(
            {
                **(self.coverage.get() or {}),
                "search": {
                    **info,
                    "analyzed_items": len(videos),
                    "excluded_records": len(rows) - len(videos),
                },
            }
        )
        return videos

    def channel(self, kind, reference):
        rows = self._request("channels", {"part": "snippet", kind: reference}).get("items", [])
        if not rows:
            raise ProviderError("Channel unavailable", "NOT_FOUND_OR_INACCESSIBLE")
        return {"id": rows[0]["id"], **rows[0]["snippet"]}

    def library(self, source, playlist_id=None):
        if source not in {"likes", "subscriptions", "playlist"}:
            raise ProviderError("Unsupported library source", "INVALID_INPUT")
        if source == "likes":
            rows = self._pages("videos", {"part": "id", "myRating": "like"})
            info = self.page_info.get() or {}
            result = self.videos([row["id"] for row in rows])
            self.coverage.set(
                {
                    **(self.coverage.get() or {}),
                    source: {
                        **info,
                        "analyzed_items": len(result),
                        "excluded_records": len(rows) - len(result),
                        "provider_limit": 1000,
                    },
                }
            )
            return result
        if source == "playlist":
            rows = self._pages("playlistItems", {"part": "snippet,contentDetails", "playlistId": playlist_id})
            info = self.page_info.get() or {}
            videos = self.videos([row["contentDetails"]["videoId"] for row in rows])
            added = {row["contentDetails"]["videoId"]: row["snippet"]["publishedAt"] for row in rows}
            self.coverage.set(
                {
                    **(self.coverage.get() or {}),
                    source: {
                        **info,
                        "analyzed_items": len(videos),
                        "excluded_records": len(rows) - len(videos),
                    },
                }
            )
            return [v.model_copy(update={"added_at": datetime.fromisoformat(added[v.id])}) for v in videos]
        all_rows = self._pages("subscriptions", {"part": "snippet", "mine": "true"})
        info = self.page_info.get() or {}
        rows = all_rows[:20]
        # One bounded upload-feed sample per channel; not watch history.
        results = []
        for row in rows:
            cid = row["snippet"]["resourceId"]["channelId"]
            results.extend(self.uploads(cid))
        self.coverage.set(
            {
                **(self.coverage.get() or {}),
                source: {
                    **info,
                    "subscribed_channels": len(all_rows),
                    "sampled_channels": len(rows),
                    "analyzed_items": len(results),
                    "upload_cap_per_channel": 5,
                    "truncated": info["truncated"] or len(all_rows) > 20,
                    "excluded_records": None,
                },
            }
        )
        return results[:100]

    def create(self, title):
        return self._request(
            "playlists",
            {"part": "snippet,status"},
            {"snippet": {"title": title}, "status": {"privacyStatus": "private"}},
        )["id"]

    def insert(self, playlist, video):
        self._request(
            "playlistItems",
            {"part": "snippet"},
            {"snippet": {"playlistId": playlist, "resourceId": {"kind": "youtube#video", "videoId": video}}},
        )

    def playlist_video_ids(self, playlist):
        response = self._request(
            "playlistItems", {"part": "snippet", "playlistId": playlist, "maxResults": 50}
        )
        if response.get("nextPageToken"):
            raise ProviderError("Playlist contents changed during verification")
        items = sorted(response["items"], key=lambda row: row["snippet"]["position"])
        return [row["snippet"]["resourceId"]["videoId"] for row in items]
