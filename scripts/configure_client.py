"""Prepare synthetic-only client snippets without editing the user's client settings."""

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def configurations(root, state_dir):
    interpreter = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    env = {
        "YOUTUBE_MCP_LIVE": "0",
        "YOUTUBE_MCP_DB": (state_dir / "synthetic.sqlite").as_posix(),
    }
    server = {"command": interpreter.as_posix(), "args": ["-m", "youtube_mcp.server"], "env": env}
    toml = "\n".join(
        [
            "# Synthetic fixture connection; merge into existing client configuration.",
            "[mcp_servers.megaknight-youtube]",
            "command = " + json.dumps(server["command"], ensure_ascii=False),
            'args = ["-m", "youtube_mcp.server"]',
            "cwd = " + json.dumps(root.as_posix(), ensure_ascii=False),
            "tool_timeout_sec = 70",
            "",
            "[mcp_servers.megaknight-youtube.env]",
            *[key + " = " + json.dumps(value, ensure_ascii=False) for key, value in env.items()],
            "",
        ]
    )
    return {"mcpServers": {"megaknight-youtube": server}}, toml


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp" / "client")
    parser.add_argument("--state-dir", type=Path)
    args = parser.parse_args()
    # Actual DB creation belongs to server startup. This generator only writes snippets.
    state_dir = args.state_dir or Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "MegaKnightYouTubeMCP"
    config, toml = configurations(ROOT, state_dir.resolve())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "mcp_config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf8")
    (args.output_dir / "codex_mcp.toml").write_text(toml, encoding="utf8")
    print(f"Prepared synthetic client snippets in {args.output_dir}")
    print("Merge the TOML snippet into your existing Codex MCP settings, then reload the connection.")
    print("No client settings, approval records, credentials or live features were changed.")


if __name__ == "__main__":
    main()
