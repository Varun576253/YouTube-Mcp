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


@pytest.mark.parametrize("write", [False, True])
def test_auth_pkce_scopes_and_channel_binding(terminal, monkeypatch, write, capsys):
    _, secrets, flows, invoke = terminal

    class Credentials:
        granted_scopes = [cli.READ_SCOPE, cli.WRITE_SCOPE] if write else [cli.READ_SCOPE]

        def to_json(self):
            return "synthetic-secret-not-to-print"

    class Flow:
        def run_local_server(self, **kwargs):
            flows.append(kwargs)
            return Credentials()

    def factory(path, scopes, **kwargs):
        flows.append({"scopes": scopes, **kwargs})
        return Flow()

    monkeypatch.setattr(cli.InstalledAppFlow, "from_client_secrets_file", factory)

    class Provider:
        def __init__(self, account, **kwargs):
            pass

        def bound_channel(self):
            return "UC" + "x" * 22

        def verify_identity(self, expected):
            assert expected == (self.bound_channel() if write else None)
            self.meter("general_units", 1)
            return self.bound_channel()

    if write:
        secrets[cli.CHANNEL_BINDING, "test"] = "UC" + "x" * 22
    monkeypatch.setattr(cli, "LiveProvider", Provider)
    invoke(["auth", "--account", "test", "--client-secrets", "outside.json", *(["--write"] if write else [])])
    assert flows[0]["autogenerate_code_verifier"] is True
    assert flows[1]["bind_addr"] == "127.0.0.1"
    assert (cli.WRITE_SCOPE in flows[0]["scopes"]) == write
    assert secrets["youtube-mcp-identity", "test"].startswith("UC")
    assert (cli.WRITE_CREDENTIALS, "test") in secrets if write else (cli.READ_CREDENTIALS, "test") in secrets
    assert "synthetic-secret-not-to-print" not in capsys.readouterr().out


def test_auth_missing_file_and_insecure_store(terminal, monkeypatch):
    invoke = terminal[-1]
    with pytest.raises(SystemExit):
        invoke(["auth"])
    monkeypatch.setattr(cli.keyring, "get_keyring", lambda: object())
    with pytest.raises(SystemExit):
        invoke(["auth", "--client-secrets", "outside.json"])


@pytest.mark.parametrize(
    "exception,code",
    [
        (ValueError("policy gate"), "POLICY_GATED"),
        (ValueError("quota budget"), "QUOTA_EXCEEDED"),
        (ValueError("expired"), "PROPOSAL_EXPIRED"),
        (ValueError("approval"), "APPROVAL_REQUIRED"),
        (ValueError("another account"), "ACCOUNT_MISMATCH"),
        (ValueError("unavailable"), "NOT_FOUND_OR_INACCESSIBLE"),
        (ValueError("No candidates"), "CONSTRAINT_UNSATISFIED"),
        (ValueError("changed"), "STALE_PROPOSAL"),
        (TimeoutError("time"), "TIMEOUT"),
        (ProviderError("rateLimitExceeded"), "RATE_LIMITED"),
    ],
)
def test_stable_errors_and_redaction(exception, code, caplog):
    s = Service(FakeProvider(), Store(":memory:"))
    assert error_code(exception) == code

    @domain_response(s)
    def failure():
        raise exception

    with pytest.raises(ToolError) as result:
        failure()
    assert json.loads(str(result.value))["error"]["code"] == code
    assert "synthetic-account" not in caplog.text


def test_unexpected_exception_does_not_leak():
    s = Service(FakeProvider(), Store(":memory:"))

    @domain_response(s)
    def failure():
        raise RuntimeError("SENSITIVE PROVIDER BODY")

    with pytest.raises(ToolError) as result:
        failure()
    assert "SENSITIVE" not in str(result.value)
    assert json.loads(str(result.value))["error"]["code"] == "INTERNAL_ERROR"


def test_server_envelopes_and_resources(monkeypatch, tmp_path):
    monkeypatch.setenv("YOUTUBE_MCP_DB", str(tmp_path / "server.sqlite"))
    monkeypatch.setenv("YOUTUBE_MCP_LIVE", "0")
    from youtube_mcp import server

    server = importlib.reload(server)
    assert server.get_video("demo0000000")["data"]["video"]["url"].startswith("https://")
    assert server.find_similar_videos("demo0000000")["data"]
    assert server.find_similar_channels("@demo")["data"]
    assert server.recommend_videos()["data"]
    assert server.analyze_library()["data"]["sample_size"] == 4
    p = server.propose_playlist(Constraints(topic="python", total_seconds=1000, max_video_seconds=600))[
        "data"
    ]
    server.service.store.put("approval", p["id"], {"hash": p["hash"]})
    operation = server.create_playlist(p["id"])["data"]
    assert operation["status"] == "complete"
    assert server.get_operation_status(p["id"])["data"]["inserted"]
    assert json.loads(server.capabilities())["watch_history"] is False
    assert json.loads(server.quota_status())["used"]
    assert json.loads(server.proposal_resource(p["id"]))["hash"] == p["hash"]
    assert json.loads(server.operation_resource(p["id"]))["id"] == p["id"]
