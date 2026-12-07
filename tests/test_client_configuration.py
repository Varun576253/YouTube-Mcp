"""The copied client settings must preserve paths, mode and isolated synthetic state."""

import importlib.util
import json
import tomllib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "configure_client.py"
spec = importlib.util.spec_from_file_location("client_config_under_test", SCRIPT)
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)


def test_client_snippets_agree_and_preserve_unicode_paths(tmp_path):
    root = tmp_path / "Mega Knight" / "学习"
    state = tmp_path / "private state"
    document, toml = config.configurations(root, state)
    server = document["mcpServers"]["megaknight-youtube"]
    native = tomllib.loads(toml)["mcp_servers"]["megaknight-youtube"]
    assert native["command"] == server["command"]
    assert native["args"] == server["args"]
    assert native["env"] == server["env"]
    assert native["env"]["YOUTUBE_MCP_LIVE"] == "0"
    assert Path(native["env"]["YOUTUBE_MCP_DB"]).parent == state
    assert not state.exists()


def test_generator_only_writes_requested_snippets(monkeypatch, tmp_path):
    import sys

    output, state = tmp_path / "snippets", tmp_path / "state"
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--output-dir", str(output), "--state-dir", str(state)])
    config.main()
    assert {p.name for p in output.iterdir()} == {"codex_mcp.toml", "mcp_config.json"}
    document = json.loads((output / "mcp_config.json").read_text(encoding="utf8"))
    assert document["mcpServers"]["megaknight-youtube"]["env"]["YOUTUBE_MCP_LIVE"] == "0"
    assert not state.exists()


def test_client_toml_preserves_non_bmp_paths(tmp_path):
    root = tmp_path / "Mega Knight \U0001f680"
    state = tmp_path / "private \U0001f512 state"
    document, toml = config.configurations(root, state)
    native = tomllib.loads(toml)["mcp_servers"]["megaknight-youtube"]
    server = document["mcpServers"]["megaknight-youtube"]
    assert native["command"] == server["command"]
    assert native["cwd"] == root.as_posix()
    assert native["env"] == server["env"]
    assert not state.exists()


def test_live_client_config_has_own_profile_and_database(tmp_path):
    document, toml = config.configurations(tmp_path, tmp_path / "private", live_account="personal")
    native = tomllib.loads(toml)["mcp_servers"]["megaknight-youtube-live"]
    assert native["env"] == document["mcpServers"]["megaknight-youtube-live"]["env"]
    assert native["env"] == {
        "YOUTUBE_MCP_LIVE": "1",
        "YOUTUBE_MCP_ACCOUNT": "personal",
        "YOUTUBE_MCP_DB": (tmp_path / "private" / "live-playlists.sqlite").as_posix(),
    }
