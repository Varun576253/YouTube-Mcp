"""Generate local MCP snippets for fixture mode or an explicit live account."""

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def configurations(root, state_dir, live_account=None):
    interpreter = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    name = "megaknight-youtube-live" if live_account else "megaknight-youtube"
    env = {
        "YOUTUBE_MCP_LIVE": "1" if live_account else "0",
        "YOUTUBE_MCP_DB": (
            state_dir / ("live-playlists.sqlite" if live_account else "synthetic.sqlite")
        ).as_posix(),
    }
    if live_account:
        env["YOUTUBE_MCP_ACCOUNT"] = live_account
    server = {"command": interpreter.as_posix(), "args": ["-m", "youtube_mcp.server"], "env": env}
    toml = "\n".join(
        [
            "# Merge into existing client configuration.",
            f"[mcp_servers.{name}]",
            "command = " + json.dumps(server["command"], ensure_ascii=False),
            'args = ["-m", "youtube_mcp.server"]',
            "cwd = " + json.dumps(root.as_posix(), ensure_ascii=False),
            "tool_timeout_sec = 70",
            "",
            f"[mcp_servers.{name}.env]",
            *[key + " = " + json.dumps(value, ensure_ascii=False) for key, value in env.items()],
            "",
        ]
    )
    return {"mcpServers": {name: server}}, toml


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp" / "client")
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--live-account", help="Generate live snippets for a locally authorized profile")
    args = parser.parse_args()
    # Actual DB creation belongs to server startup. This generator only writes snippets.
    state_dir = args.state_dir or Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "MegaKnightYouTubeMCP"
    config, toml = configurations(ROOT, state_dir.resolve(), args.live_account)
    suffix = "_live" if args.live_account else ""
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / f"mcp_config{suffix}.json").write_text(
        json.dumps(config, indent=2) + "\n", encoding="utf8"
    )
    (args.output_dir / f"codex_mcp{suffix}.toml").write_text(toml, encoding="utf8")
    print(f"Prepared {'live' if args.live_account else 'synthetic'} client snippets in {args.output_dir}")
    print("Merge the TOML snippet into your existing Codex MCP settings, then reload the connection.")
    print("No client settings, approval records, credentials or live features were changed.")


if __name__ == "__main__":
    main()
