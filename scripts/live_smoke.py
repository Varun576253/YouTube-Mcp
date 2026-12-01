"""Opt-in, read-only live smoke. No discovery, derived analytics, or mutations."""

import json
import os
import sys
import time

import keyring

from youtube_mcp.models import video_id
from youtube_mcp.providers import LiveProvider
from youtube_mcp.store import Store


def main():
    if os.getenv("YOUTUBE_MCP_LIVE_READ_AUTHORIZED") != "yes":
        raise SystemExit("BLOCKED: live read authorization not configured")
    account, reference = os.getenv("YOUTUBE_MCP_ACCOUNT"), os.getenv("YOUTUBE_MCP_SMOKE_VIDEO")
    if not account or not reference:
        raise SystemExit("BLOCKED: select an authorized profile and public smoke video")
    if not os.getenv("YOUTUBE_MCP_DB"):
        raise SystemExit("BLOCKED: configure a private persistent smoke ledger outside checkout")
    expected = keyring.get_password("youtube-mcp-identity", account)
    if not expected:
        raise SystemExit("BLOCKED: trusted auth CLI must bind the account first")
    provider, store = LiveProvider(account), Store()
    identifier = video_id(reference)
    reservation = store.reserve({"general_units": 2}, {"general_units": 5})
    deadline = time.monotonic() + 30

    def charge(bucket, cost):
        if time.monotonic() >= deadline:
            raise TimeoutError("Live read workflow deadline reached before dispatch")
        store.charge(reservation, bucket, cost)

    provider.meter = charge
    provider.quota_exhausted = store.block_quota
    provider.timeout = lambda: max(0.001, min(10, deadline - time.monotonic()))
    try:
        provider.verify_identity(expected)
        result = provider.videos([identifier])
        if not result:
            raise SystemExit("Selected metadata is unavailable; no live success claimed")
    finally:
        store.release(reservation)
    # Never upload tokens, account IDs, titles or the private ledger as artifacts.
    print(
        json.dumps(
            {
                "status": "pass",
                "mode": "live read only",
                "metadata_received": bool(result),
                "quota": store.quota(),
                "python": sys.version.split()[0],
            }
        )
    )


if __name__ == "__main__":
    main()
