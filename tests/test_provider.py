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
