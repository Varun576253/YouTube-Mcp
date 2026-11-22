"""Trusted UI tests use synthetic terminal/credential doubles, never real approval."""

import importlib
import json
import sys
import time

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from youtube_mcp import cli
from youtube_mcp.models import Constraints
from youtube_mcp.providers import FakeProvider, ProviderError
from youtube_mcp.responses import domain_response, error_code
from youtube_mcp.service import Service
from youtube_mcp.store import Store


@pytest.fixture
def terminal(monkeypatch):
    store = Store(":memory:")
    secrets, flows = {}, []
    monkeypatch.setattr(cli, "Store", lambda: store)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(
        cli.keyring, "set_password", lambda svc, alias, raw: secrets.__setitem__((svc, alias), raw)
    )
    monkeypatch.setattr(cli.keyring, "delete_password", lambda svc, alias: secrets.pop((svc, alias), None))
    monkeypatch.setattr(
        cli.keyring, "get_keyring", lambda: type("Vault", (), {"__module__": "keyring.backends.Windows"})()
    )

    def invoke(args, answer=""):
        monkeypatch.setattr(sys, "argv", ["youtube-approve", *args])
        monkeypatch.setattr("builtins.input", lambda prompt: answer)
        return cli.main()

    return store, secrets, flows, invoke


def test_terminal_approval_reject_and_delete_doubles(terminal):
    store, secrets, _, invoke = terminal
    s = Service(FakeProvider(), store)
    p = s.propose_playlist(Constraints(topic="python", total_seconds=1000, max_video_seconds=600))
    with pytest.raises(SystemExit):
        invoke(["approve", p["id"]], "wrong hash")
    invoke(["approve", p["id"]], p["hash"])
    assert store.get("approval", p["id"])["trusted_source"] == "interactive terminal"
    invoke(["reject", p["id"]])
    with pytest.raises(SystemExit):
        invoke(["approve", p["id"]], p["hash"])
    with pytest.raises(ValueError):
        s.create_playlist(p["id"])
    assert "create" not in s.provider.calls
    with pytest.raises(SystemExit):
        invoke(["delete-data"], "cancel")
    invoke(["delete-data"], "DELETE")
    with pytest.raises(ValueError):
        store.get("proposal", p["id"])
    assert secrets == {}


def test_terminal_refuses_redirected_or_wrong_account(terminal, monkeypatch):
    store, _, _, invoke = terminal
    p = Service(FakeProvider(), store).propose_playlist(
        Constraints(topic="python", total_seconds=1000, max_video_seconds=600)
    )
    with pytest.raises(SystemExit):
        invoke(["approve", p["id"], "--account", "wrong"], p["hash"])
    p["expires"] = time.time() - 1
    store.put("proposal", p["id"], p)
    with pytest.raises(SystemExit):
        invoke(["approve", p["id"]], p["hash"])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    with pytest.raises(SystemExit):
        invoke(["approve", p["id"]], p["hash"])


def test_auth_missing_file_and_insecure_store(terminal, monkeypatch):
    invoke = terminal[-1]
    with pytest.raises(SystemExit):
        invoke(["auth"])
    monkeypatch.setattr(cli.keyring, "get_keyring", lambda: object())
    with pytest.raises(SystemExit):
        invoke(["auth", "--client-secrets", "outside.json"])
