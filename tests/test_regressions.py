"""Regression cases discovered during the 2026-11-09 requirements audit."""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from youtube_mcp.models import Constraints, channel_ref, rank, video_id
from youtube_mcp.providers import FakeProvider
from youtube_mcp.service import Service
from youtube_mcp.store import Store


def test_store_preserves_existing_parent_permissions(tmp_path):
    import os
    import stat

    parent = tmp_path / "existing-shared-parent"
    parent.mkdir()
    if os.name != "nt":
        parent.chmod(0o755)
    before = stat.S_IMODE(parent.stat().st_mode)
    store = Store(str(parent / "state.sqlite"))
    store.put("cache", "example", {"account": "synthetic", "expires": time.time() + 60})
    store.db.close()
    assert stat.S_IMODE(parent.stat().st_mode) == before


def test_store_creates_private_new_parent(tmp_path):
    import os
    import stat

    parent = tmp_path / "new-private-profile"
    store = Store(str(parent / "state.sqlite"))
    store.db.close()
    if os.name != "nt":
        assert stat.S_IMODE(parent.stat().st_mode) == 0o700
        assert stat.S_IMODE((parent / "state.sqlite").stat().st_mode) == 0o600
