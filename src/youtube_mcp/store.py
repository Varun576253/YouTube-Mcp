"""Atomic daily quota reservations; Pacific calendar day, charge before dispatch."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo

from .errors import DomainError


def serialized(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self.lock:
            return method(self, *args, **kwargs)

    return wrapper


class Store:
    def __init__(self, path=None):
        path = path or os.environ.get("YOUTUBE_MCP_DB", str(Path.home() / ".youtube-mcp" / "state.sqlite"))
        if path != ":memory:":
            try:
                Path(path).parent.mkdir(mode=0o700, parents=True)
            except FileExistsError:
                pass  # Never change permissions of an existing/shared parent directory.
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.db.execute("PRAGMA secure_delete=ON")
        if path != ":memory:" and os.name != "nt":
            Path(path).chmod(0o600)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS state (kind TEXT, id TEXT, data TEXT, PRIMARY KEY(kind,id))"
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS quota_usage (day TEXT, bucket TEXT, used INTEGER, PRIMARY KEY(day,bucket))"
        )
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, day TEXT, remaining TEXT, expires REAL)"
        )
        self.db.commit()
        self.purge_expired()

    @staticmethod
    def day():
        return datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()

    @staticmethod
    def reset_at():
        zone = ZoneInfo("America/Los_Angeles")
        now = datetime.now(zone)
        return (
            datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), zone)
            .astimezone(UTC)
            .isoformat()
        )
