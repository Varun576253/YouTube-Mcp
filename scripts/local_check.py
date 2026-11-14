"""Execute local-check; each real subprocess and stdio smoke has its own result."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def smoke(db, timeout=45):
    # Bound startup outside the event loop: asyncio itself may fail to initialize.
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--smoke-db", str(db)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if result.returncode:
        raise RuntimeError("MCP smoke worker failed; inspect the local runtime.")
    return json.loads(result.stdout)


def smoke_worker(db):
    # Import inside the step so a missing SDK is reported as a failed check.
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters

    async def fetch():
        async with Client(
            StdioServerParameters(
                command=sys.executable,
                args=["-m", "youtube_mcp.server"],
                env={**os.environ, "YOUTUBE_MCP_LIVE": "0", "YOUTUBE_MCP_DB": str(db)},
            )
        ) as client:
            result = await client.call_tool("get_video", {"reference": "demo0000000"})
            if result.is_error:
                raise RuntimeError("Read-only MCP fetch failed")
            response = result.structured_content or json.loads(result.content[0].text)
            assert response.get("result", response)["data"]["video"]["id"] == "demo0000000"
            return {"server_start": "pass", "read_only_fetch": "pass", "transport": "official SDK stdio"}

    return asyncio.run(fetch())


def command_step(name, command, root, timeout=180):
    """A broken setup or hung child must still produce a usable failure report."""
    try:
        result = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        return {
            "step": name,
            "command": command,
            "returncode": result.returncode,
            "status": "pass" if result.returncode == 0 else "fail",
            "output_tail": (result.stdout + result.stderr)[-2000:],
        }
    except subprocess.TimeoutExpired:
        return {
            "step": name,
            "command": command,
            "returncode": None,
            "status": "fail",
            "error_type": "TimeoutExpired",
            "message": f"Step exceeded {timeout} seconds.",
        }
    except OSError as error:
        # OS errors may contain private paths; expose only their class.
        return {
            "step": name,
            "command": command,
            "returncode": None,
            "status": "fail",
            "error_type": type(error).__name__,
            "message": "Could not start the check; inspect local setup.",
        }


def run(root):
    results = []
    for name, command in [
        ("build", [sys.executable, "-m", "build", "--no-isolation"]),
        ("lint", [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"]),
        ("tests", [sys.executable, "-m", "pytest", "-q"]),
        ("knowledge", [sys.executable, "scripts/validate_repository.py"]),
    ]:
        results.append(command_step(name, command, root))
    with tempfile.TemporaryDirectory() as directory:
        try:
            results.append({"step": "stdio", "status": "pass", **smoke(Path(directory) / "smoke.sqlite")})
        except Exception as error:  # noqa: BLE001 - sanitize/report boundary failures
            results.append({"step": "stdio", "status": "fail", "error_type": type(error).__name__})
    return {
        "skill": "local-check",
        "mode": "synthetic",
        "steps": results,
        "status": "pass" if all(r["status"] == "pass" for r in results) else "fail",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--smoke-db", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.smoke_db is not None:
        print(json.dumps(smoke_worker(args.smoke_db)))
        return
    report = run(args.root)
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf8")
    print(text)
    raise SystemExit(report["status"] != "pass")


if __name__ == "__main__":
    main()
