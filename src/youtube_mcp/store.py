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

    @serialized
    def block_quota(self):
        self.put("quota_stop", self.day(), {"reset_at": self.reset_at()})

    @serialized
    def purge_expired(self):
        now = time.time()
        for kind, identifier, data in self.db.execute(
            "SELECT kind,id,data FROM state WHERE kind IN ('proposal','cache')"
        ).fetchall():
            value = json.loads(data)
            if now >= value.get("expires", 0) + (86400 if kind == "proposal" else 0):
                self.db.execute("DELETE FROM state WHERE kind=? AND id=?", (kind, identifier))
                self.db.execute("DELETE FROM state WHERE kind='approval' AND id=?", (identifier,))
        self.db.execute("DELETE FROM reservations WHERE expires < ?", (now,))
        self.db.commit()

    @serialized
    def put(self, kind, identifier, value):
        self.db.execute("INSERT OR REPLACE INTO state VALUES(?,?,?)", (kind, identifier, json.dumps(value)))
        self.db.commit()

    @serialized
    def get(self, kind, identifier):
        self.purge_expired()
        row = self.db.execute("SELECT data FROM state WHERE kind=? AND id=?", (kind, identifier)).fetchone()
        if not row:
            raise ValueError("Unknown record")
        return json.loads(row[0])

    @serialized
    def delete_user_data(self, account=None):
        if account is None:  # test / explicitly dedicated single-profile database
            self.db.execute("DELETE FROM state")
        else:
            for kind, identifier, raw in self.db.execute("SELECT kind,id,data FROM state").fetchall():
                value = json.loads(raw)
                if value.get("account") == account:
                    self.db.execute("DELETE FROM state WHERE kind=? AND id=?", (kind, identifier))
                    if kind == "proposal":
                        self.db.execute("DELETE FROM state WHERE kind='approval' AND id=?", (identifier,))
        self.db.commit()

    @serialized
    def reserve(self, costs, limits):
        day = self.day()
        identifier = str(uuid.uuid4())
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("SELECT 1 FROM state WHERE kind='quota_stop' AND id=?", (day,)).fetchone():
                raise ValueError("Upstream quota exhausted; wait for Pacific reset before any provider call")
            self.db.execute("DELETE FROM reservations WHERE expires < ?", (time.time(),))
            used = dict(self.db.execute("SELECT bucket,used FROM quota_usage WHERE day=?", (day,)))
            held = {}
            for row in self.db.execute("SELECT remaining FROM reservations WHERE day=?", (day,)):
                for bucket, cost in json.loads(row[0]).items():
                    held[bucket] = held.get(bucket, 0) + cost
            if any(used.get(k, 0) + held.get(k, 0) + v > limits.get(k, 0) for k, v in costs.items()):
                raise ValueError("Workflow quota budget exceeded before any provider call")
            self.db.execute(
                "INSERT INTO reservations VALUES(?,?,?,?)",
                (identifier, day, json.dumps(costs), time.time() + 600),
            )
        return identifier

    @serialized
    def charge(self, identifier, bucket, cost):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute(
                "SELECT 1 FROM state WHERE kind='quota_stop' AND id=?", (self.day(),)
            ).fetchone():
                raise ValueError("Upstream quota exhausted; wait for Pacific reset before any provider call")
            row = self.db.execute(
                "SELECT day,remaining,expires FROM reservations WHERE id=?", (identifier,)
            ).fetchone()
            if not row or row[0] != self.day() or row[2] < time.time():
                raise ValueError("Quota reservation expired or day changed; restart workflow")
            remaining = json.loads(row[1])
            if remaining.get(bucket, 0) < cost:
                raise ValueError("Provider call exceeds reserved workflow; request blocked")
            remaining[bucket] -= cost
            self.db.execute(
                "UPDATE reservations SET remaining=? WHERE id=?", (json.dumps(remaining), identifier)
            )
            self.db.execute(
                "INSERT INTO quota_usage VALUES(?,?,?) ON CONFLICT(day,bucket) DO UPDATE SET used=used+excluded.used",
                (row[0], bucket, cost),
            )

    @serialized
    def release(self, identifier):
        self.db.execute("DELETE FROM reservations WHERE id=?", (identifier,))
        self.db.commit()

    @serialized
    def quota(self):
        return dict(self.db.execute("SELECT bucket,used FROM quota_usage WHERE day=?", (self.day(),)))

    @serialized
    def cached(self, key):
        try:
            entry = self.get("cache", key)
            if entry["expires"] > time.time():
                return entry["value"]
        except ValueError:
            pass
        return None

    @serialized
    def record_approval(self, identifier, approval):
        with self.db:
            updated = self.db.execute(
                """INSERT INTO state VALUES ('approval', ?, ?)
                ON CONFLICT(kind,id) DO UPDATE SET data=excluded.data
                WHERE json_extract(state.data, '$.consumed_at') IS NULL""",
                (identifier, json.dumps(approval)),
            )
            if not updated.rowcount:
                raise DomainError("APPROVAL_REQUIRED", "Approval already used; inspect the saved operation")

    @serialized
    def claim_operation(self, identifier, operation, expected_hash):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            approval = self.db.execute(
                "SELECT data FROM state WHERE kind='approval' AND id=?", (identifier,)
            ).fetchone()
            proposal = self.db.execute(
                "SELECT data FROM state WHERE kind='proposal' AND id=?", (identifier,)
            ).fetchone()
            if not approval or not proposal:
                raise DomainError("APPROVAL_REQUIRED", "Approval required")
            consent, preview = json.loads(approval[0]), json.loads(proposal[0])
            if (
                preview["account"] != operation["account"]
                or preview["provider_mode"] != operation["provider_mode"]
                or consent.get("account", preview["account"]) != operation["account"]
                or consent.get("provider_mode", preview["provider_mode"]) != operation["provider_mode"]
            ):
                raise DomainError("ACCOUNT_MISMATCH", "Approval belongs to another account or provider mode")
            if preview["expires"] <= time.time():
                raise DomainError("PROPOSAL_EXPIRED", "Proposal expired before operation claim")
            digest = hashlib.sha256(
                json.dumps(
                    {k: v for k, v in preview.items() if k != "hash"}, sort_keys=True, separators=(",", ":")
                ).encode()
            ).hexdigest()
            if self.db.execute(
                "SELECT 1 FROM state WHERE kind='rejection' AND id=?", (identifier,)
            ).fetchone():
                raise DomainError("APPROVAL_REQUIRED", "Approval rejected; generate a fresh preview")
            if consent.get("consumed_at"):
                raise DomainError("APPROVAL_REQUIRED", "Approval consumed; cannot claim a second operation")
            if (
                consent.get("hash") != expected_hash
                or preview.get("hash") != expected_hash
                or digest != expected_hash
            ):
                raise DomainError(
                    "STALE_PROPOSAL", "Proposal or approval hash changed before operation claim"
                )
            self.db.execute(
                "INSERT INTO state VALUES('operation',?,?)", (operation["id"], json.dumps(operation))
            )
            consent.update(
                consumed_at=time.time(), account=operation["account"], operation_id=operation["id"]
            )
            self.db.execute(
                "UPDATE state SET data=? WHERE kind='approval' AND id=?", (json.dumps(consent), identifier)
            )

    @serialized
    def held_quota(self):
        held = {}
        for (raw,) in self.db.execute(
            "SELECT remaining FROM reservations WHERE day=? AND expires>?", (self.day(), time.time())
        ):
            for bucket, cost in json.loads(raw).items():
                held[bucket] = held.get(bucket, 0) + cost
        return held
