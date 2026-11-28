import json

import httpx
import pytest

from youtube_mcp.providers import READ_SCOPE, LiveProvider, ProviderError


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
    return lambda handler: LiveProvider("fixture-account", httpx.MockTransport(handler))


@pytest.mark.parametrize(
    "reason", ["quotaExceeded", "youtubeSignupRequired", "rateLimitExceeded", "forbidden", "authError"]
)
def test_structured_errors(api, reason):
    p = api(lambda r: httpx.Response(403, json={"error": {"errors": [{"reason": reason}]}}))
    with pytest.raises(ProviderError, match=reason):
        p.videos(["demo0000000"])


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
