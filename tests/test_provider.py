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
