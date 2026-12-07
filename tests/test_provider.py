import json
import sys

import httpx
import pytest

from youtube_mcp.providers import (
    CHANNEL_BINDING,
    READ_CREDENTIALS,
    READ_SCOPE,
    WRITE_CREDENTIALS,
    LiveProvider,
    ProviderError,
)


class Credential:
    valid = True
    token = "synthetic-fixture-token"

    def has_scopes(self, scopes):
        return True


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(
        "youtube_mcp.providers.keyring.get_keyring",
        lambda: type("Vault", (), {"__module__": "keyring.backends.Windows"})(),
    )
    monkeypatch.setattr("youtube_mcp.providers.keyring.get_password", lambda *a: "{}")
    monkeypatch.setattr(
        "youtube_mcp.providers.Credentials.from_authorized_user_info", lambda *a: Credential()
    )
    return lambda handler, **kwargs: LiveProvider("fixture-account", httpx.MockTransport(handler), **kwargs)


def test_official_video_adapter(api):
    def handler(request):
        assert request.url.host == "www.googleapis.com"
        assert request.url.path == "/youtube/v3/videos"
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "demo0000000",
                        "snippet": {
                            "title": "Example",
                            "channelId": "UC" + "a" * 22,
                            "channelTitle": "Demo",
                            "publishedAt": "2026-01-01T00:00:00Z",
                        },
                        "contentDetails": {"duration": "PT5M"},
                    }
                ]
            },
        )

    rows = api(handler).videos(["demo0000000"])
    assert rows[0].duration_seconds == 300
    assert rows[0].tags == []


@pytest.mark.parametrize(
    "reason", ["quotaExceeded", "youtubeSignupRequired", "rateLimitExceeded", "forbidden", "authError"]
)
def test_structured_errors(api, reason):
    p = api(lambda r: httpx.Response(403, json={"error": {"errors": [{"reason": reason}]}}))
    with pytest.raises(ProviderError, match=reason):
        p.videos(["demo0000000"])


def test_private_deleted_and_bounded_pages(api):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"items": [], "nextPageToken": "more"})

    p = api(handler)
    assert p.library("likes") == []
    assert len(seen) == 2


def test_write_private(api):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "PLfixture"})

    p = api(handler, credential_service=WRITE_CREDENTIALS)
    assert p.create("Demo") == "PLfixture"
    assert bodies[0]["status"]["privacyStatus"] == "private"


@pytest.mark.parametrize("verified", [True, False])
def test_live_proposal_terminal_save_and_mcp_url(api, monkeypatch, capsys, verified):
    from youtube_mcp import cli
    from youtube_mcp.models import Constraints
    from youtube_mcp.service import Service
    from youtube_mcp.store import Store

    first, second, excluded = "vidaaaa0001", "vidaaaa0002", "vidaaaa0003"
    channel_id = "UC" + "x" * 22
    inserted, writes, vault_reads = [], [], []
    store = Store(":memory:")

    def vault(service, account):
        assert account == "fixture-account"
        vault_reads.append(service)
        return channel_id if service == CHANNEL_BINDING else "{}"

    def handler(request):
        assert request.url.host == "www.googleapis.com"
        endpoint = request.url.path.rsplit("/", 1)[-1]
        if request.method == "POST":
            body = json.loads(request.content)
            writes.append((endpoint, body))
            if endpoint == "playlists":
                assert body == {
                    "snippet": {"title": "Python practice"},
                    "status": {"privacyStatus": "private"},
                }
                return httpx.Response(200, json={"id": "PLfixture"})
            assert endpoint == "playlistItems" and body["snippet"]["playlistId"] == "PLfixture"
            inserted.append(body["snippet"]["resourceId"]["videoId"])
            return httpx.Response(200, json={"id": f"item-{len(inserted)}"})
        if endpoint == "channels":
            assert request.url.params["mine"] == "true"
            return httpx.Response(200, json={"items": [{"id": channel_id}]})
        if endpoint == "search":
            assert request.url.params["q"] == "Python"
            assert request.url.params["order"] == "relevance"
            assert request.url.params["relevanceLanguage"] == "en"
            return httpx.Response(
                200,
                json={"items": [{"id": {"videoId": identifier}} for identifier in [first, second, excluded]]},
            )
        if endpoint == "playlistItems":
            assert request.url.params["playlistId"] == "PLfixture"
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"snippet": {"position": position, "resourceId": {"videoId": identifier}}}
                        for position, identifier in enumerate(inserted if verified else inserted[::-1])
                    ]
                },
            )
        assert endpoint == "videos"
        ids = request.url.params["id"].split(",")
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": identifier,
                        "snippet": {
                            "title": f"Python lesson {identifier[-1]}",
                            "channelId": channel_id,
                            "channelTitle": "Fixture channel",
                            "defaultAudioLanguage": "fr" if identifier == excluded else "en-US",
                        },
                        "contentDetails": {"duration": "PT4M"},
                    }
                    for identifier in reversed(ids)
                ]
            },
        )

    monkeypatch.setattr("youtube_mcp.providers.keyring.get_password", vault)
    reader = Service(api(handler), store)
    preview = reader.propose_playlist(
        Constraints(topic="Python", total_seconds=900, max_video_seconds=300, language="en"),
        "Python practice",
    )
    assert [video["id"] for video in preview["videos"]] == [first, second]
    assert preview["videos"][0]["url"] == f"https://www.youtube.com/watch?v={first}"
    assert preview["channel_id"] == channel_id
    with pytest.raises(ValueError, match="trusted terminal"):
        reader.create_playlist(preview["id"])
    assert not writes and set(vault_reads) == {READ_CREDENTIALS, CHANNEL_BINDING}

    monkeypatch.setattr(cli, "Store", lambda: store)
    monkeypatch.setattr(cli, "LiveProvider", lambda _account, **kwargs: api(handler, **kwargs))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(
        sys, "argv", ["youtube-approve", "approve", preview["id"], "--account", "fixture-account"]
    )
    monkeypatch.setattr("builtins.input", lambda _prompt: "incorrect")
    with pytest.raises(SystemExit):
        cli.main()
    assert not writes
    monkeypatch.setattr("builtins.input", lambda _prompt: preview["hash"])
    cli.main()
    operation = reader.create_playlist(preview["id"])
    assert operation["playlist_url"] == "https://www.youtube.com/playlist?list=PLfixture"
    assert operation["status"] == ("complete" if verified else "needs_reconciliation")
    assert inserted == [first, second] and vault_reads.count(WRITE_CREDENTIALS) == 1
    assert operation["playlist_url"] in capsys.readouterr().out
    cli.main()
    assert len(writes) == 3


def test_token_expiry_and_missing_scope(monkeypatch, api):
    class Expired(Credential):
        valid = False

        def refresh(self, request):
            raise RuntimeError("must not log token")

    monkeypatch.setattr("youtube_mcp.providers.Credentials.from_authorized_user_info", lambda *a: Expired())
    with pytest.raises(ProviderError, match="reauthorize"):
        api(lambda r: None).videos(["demo0000000"])

    class ReadOnly(Credential):
        def has_scopes(self, scopes):
            return scopes == [READ_SCOPE]

    monkeypatch.setattr("youtube_mcp.providers.Credentials.from_authorized_user_info", lambda *a: ReadOnly())
    with pytest.raises(ProviderError, match="write authorization"):
        api(lambda r: None, credential_service=WRITE_CREDENTIALS).create("Demo")


def test_refresh_success_once_and_persist(monkeypatch, api):
    calls, saved = [], []

    class Expired(Credential):
        valid = False

        def refresh(self, request):
            calls.append("refresh")
            self.valid = True

        def to_json(self):
            return "synthetic-refreshed-credentials"

    credentials = Expired()
    monkeypatch.setattr("youtube_mcp.providers.Credentials.from_authorized_user_info", lambda *a: credentials)
    monkeypatch.setattr("youtube_mcp.providers.keyring.set_password", lambda *a: saved.append(a))
    p = api(lambda r: httpx.Response(200, json={"items": []}))
    p.videos(["demo0000000"])
    p.videos(["demo0000000"])
    assert calls == ["refresh"] and len(saved) == 1


def test_failed_attempt_charged_and_quota_stop_persistent(api):
    from youtube_mcp.service import Service
    from youtube_mcp.store import Store

    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(403, json={"error": {"errors": [{"reason": "quotaExceeded"}]}})

    store = Store(":memory:")
    s = Service(api(handler), store)
    with pytest.raises(ProviderError, match="quotaExceeded"):
        s.get_video("demo0000000")
    assert store.quota()["general_units"] == 1
    assert store.held_quota() == {}
    with pytest.raises(ValueError, match="Upstream quota"):
        Service(api(handler), store).get_video("demo0000000")
    assert len(requests) == 1


def test_uploads_subscriptions_and_playlist_mapping(api):
    seen = []

    def handler(request):
        endpoint = request.url.path.rsplit("/", 1)[1]
        seen.append(endpoint)
        if endpoint == "subscriptions":
            return httpx.Response(
                200, json={"items": [{"snippet": {"resourceId": {"channelId": "UC" + "a" * 22}}}]}
            )
        if endpoint == "channels":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": "UC" + "a" * 22,
                            "snippet": {"title": "Demo"},
                            "contentDetails": {"relatedPlaylists": {"uploads": "UUfixture"}},
                        }
                    ]
                },
            )
        if endpoint == "playlistItems":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "contentDetails": {"videoId": "demo0000000"},
                            "snippet": {"publishedAt": "2026-06-01T00:00:00Z"},
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "demo0000000",
                        "snippet": {"title": "Demo", "channelId": "UC" + "a" * 22, "channelTitle": "Demo"},
                        "contentDetails": {"duration": "PT0S"},
                    }
                ]
            },
        )

    p = api(handler)
    assert p.verify_identity("UC" + "a" * 22) == "UC" + "a" * 22
    assert p.channel("forHandle", "@demo")["title"] == "Demo"
    assert p.library("subscriptions")[0].duration_seconds is None
    assert p.coverage.get()["subscriptions"]["subscribed_channels"] == 1
    assert p.library("playlist", "PLsynthetic01")[0].added_at.year == 2026
    assert p.coverage.get()["playlist"]["pages"] == 1
    with pytest.raises(ProviderError, match="changed"):
        p.verify_identity("other")
    api(handler, credential_service=WRITE_CREDENTIALS).insert("PLsynthetic01", "demo0000000")
    assert "playlistItems" in seen


def test_channel_missing_and_empty_uploads(api):
    p = api(lambda r: httpx.Response(200, json={"items": []}))
    assert p.uploads("UC" + "a" * 22) == []
    with pytest.raises(ProviderError, match="Channel unavailable"):
        p.channel("forHandle", "@absent")
    with pytest.raises(ProviderError, match="youtubeSignupRequired"):
        p.verify_identity()


@pytest.mark.parametrize(
    "status,body,code",
    [
        (429, "not-json", "RATE_LIMITED"),
        (401, {}, "AUTH_REQUIRED"),
        (500, {"error": {"errors": []}}, "PROVIDER_FAILURE"),
    ],
)
def test_error_body_redaction(api, status, body, code):
    p = api(
        lambda r: (
            httpx.Response(status, json=body)
            if not isinstance(body, str)
            else httpx.Response(status, text=body)
        )
    )
    with pytest.raises(ProviderError) as error:
        p.videos(["demo0000000"])
    assert error.value.code == code
    assert "not-json" not in str(error.value)


def test_missing_invalid_and_unavailable_credential_store(monkeypatch):
    monkeypatch.setattr(
        "youtube_mcp.providers.keyring.get_keyring",
        lambda: type("Vault", (), {"__module__": "keyring.backends.Windows"})(),
    )
    p = LiveProvider("fixture-account", httpx.MockTransport(lambda r: None))
    monkeypatch.setattr("youtube_mcp.providers.keyring.get_password", lambda *a: None)
    with pytest.raises(ProviderError, match="authorization required"):
        p.videos(["demo0000000"])
    monkeypatch.setattr("youtube_mcp.providers.keyring.get_password", lambda *a: "invalid json")
    with pytest.raises(ProviderError, match="Invalid stored"):
        p.videos(["demo0000000"])

    def failure(*args):
        raise RuntimeError("SENSITIVE")

    monkeypatch.setattr("youtube_mcp.providers.keyring.get_password", failure)
    with pytest.raises(ProviderError) as error:
        p.videos(["demo0000000"])
    assert "SENSITIVE" not in str(error.value)


def test_transport_timeout_is_charged_and_never_retried(api):
    from youtube_mcp.service import Service
    from youtube_mcp.store import Store

    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("SENSITIVE", request=request)

    s = Service(api(handler), Store(":memory:"))
    with pytest.raises(ProviderError):
        s.get_video("demo0000000")
    assert s.store.quota() == {"general_units": 1}
    assert s.store.held_quota() == {}
    assert len(calls) == 1


def test_live_adapter_refuses_plaintext_keyring(monkeypatch):
    monkeypatch.setattr("youtube_mcp.providers.keyring.get_keyring", lambda: object())

    def must_not_read(*args):
        raise AssertionError("Credential read must not occur with unsupported backend")

    monkeypatch.setattr("youtube_mcp.providers.keyring.get_password", must_not_read)
    provider = LiveProvider("synthetic-unconfigured", httpx.MockTransport(lambda r: None))
    with pytest.raises(ProviderError, match="credential store"):
        provider.videos(["demo0000000"])


def test_auth_revocation_purges_only_own_cached_data(api):
    import time

    from youtube_mcp.service import Service
    from youtube_mcp.store import Store

    store = Store(":memory:")
    store.put("cache", "own", {"account": "fixture-account", "expires": time.time() + 100, "value": "own"})
    store.put("cache", "other", {"account": "another", "expires": time.time() + 100, "value": "other"})
    service = Service(
        api(lambda r: httpx.Response(401, json={"error": {"errors": [{"reason": "authError"}]}})), store
    )
    with pytest.raises(ProviderError):
        service.get_video("demo0000000")
    assert store.cached("own") is None
    assert store.cached("other") == "other"
