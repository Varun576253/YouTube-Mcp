"""Local review regressions. Consent records are synthetic test doubles only."""

import time

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from youtube_mcp.models import Constraints
from youtube_mcp.providers import FakeProvider
from youtube_mcp.responses import domain_response, error_code
from youtube_mcp.service import Service
from youtube_mcp.store import Store


@pytest.fixture
def service():
    return Service(FakeProvider(), Store(":memory:"))


def proposal_with_test_consent(service):
    proposal = service.propose_playlist(
        Constraints(topic="python", total_seconds=1000, max_video_seconds=600, language="en")
    )
    service.store.put("approval", proposal["id"], {"hash": proposal["hash"]})
    return proposal


def test_channel_identity_collisions_consistent_across_periods(service):
    service.provider.data = service.provider.data[:4]
    for video, letter in zip(service.provider.data, ["a", "b", "a", "c"]):
        video.channel_id = "UC" + letter * 22
        video.channel_title = "Shared display name"
    periods = [
        {"start": "2026-06-01T00:00:00Z", "end": "2026-08-01T00:00:00Z"},
        {"start": "2026-08-01T00:00:00Z", "end": "2026-10-01T00:00:00Z"},
    ]
    report = service.analyze_library(["likes", "playlist"], "PLsynthetic01", periods=periods)
    expected = [
        {"channel_id": "UC" + letter * 22, "channel_title": "Shared display name", "video_count": count}
        for letter, count in [("a", 2), ("b", 1), ("c", 1)]
    ]
    assert report["sample_size"] == 4  # Combined-source duplicates must not inflate counts.
    assert report["top_channels"] == expected
    assert report["period_comparison"]["top_channels"] == [
        [{**expected[0], "video_count": 1}, expected[1]],
        [{**expected[0], "video_count": 1}, expected[2]],
    ]
    assert sum(item["video_count"] for item in report["top_channels"]) == report["sample_size"]
    service.provider.data.reverse()
    reversed_report = service.analyze_library("playlist", "PLsynthetic01", periods=periods)
    assert reversed_report["top_channels"] == expected
    assert reversed_report["period_comparison"]["top_channels"] == report["period_comparison"]["top_channels"]


def test_channel_title_selection_is_deterministic_for_one_identity(service):
    service.provider.data = service.provider.data[:2]
    for video, title in zip(service.provider.data, ["Z title", "A title"]):
        video.channel_id = "UC" + "a" * 22
        video.channel_title = title
    report = service.analyze_library()
    assert report["top_channels"] == [
        {"channel_id": "UC" + "a" * 22, "channel_title": "A title", "video_count": 2}
    ]


def test_split_and_empty_history_use_channel_record_shape(service):
    report = service.analyze_library("playlist", "PLsynthetic01", split_at="2026-07-01T00:00:00Z")
    first, second = report["period_comparison"]["top_channels"]
    assert sum(row["video_count"] for row in first) == 1
    assert sum(row["video_count"] for row in second) == 3
    assert all(set(row) == {"channel_id", "channel_title", "video_count"} for row in first + second)
    empty = service.analyze_library("likes", split_at="2026-07-01T00:00:00Z")
    assert empty["period_comparison"]["top_channels"] == [[], []]
    service.provider.data = []
    assert service.analyze_library()["top_channels"] == []


@pytest.mark.parametrize("code", ["PROPOSAL_EXPIRED", "STALE_PROPOSAL", "ACCOUNT_MISMATCH"])
def test_typed_approval_codes_are_independent_of_message_words(code):
    from youtube_mcp.errors import DomainError

    assert error_code(DomainError(code, "approval expired changed another account")) == code


def test_quota_stop_preserves_zero_dispatch_and_recovers_next_day(tmp_path):
    first, second = Store(str(tmp_path / "quota.sqlite")), Store(str(tmp_path / "quota.sqlite"))
    day = ["2026-11-09"]
    first.day = second.day = lambda: day[0]
    service = Service(FakeProvider(), first)
    try:
        service.reserve(general=1)
        reservation = service.reservation.get()
        second.block_quota()
        with pytest.raises(ValueError, match="Upstream quota exhausted"):
            service.provider.videos(["demo0000000"])
        assert service.provider.calls == []
        assert first.quota() == {}
        first.release(reservation)
        day[0] = "2026-11-10"
        assert service.get_video("demo0000000")["video"]["id"] == "demo0000000"
        assert first.quota() == {"general_units": 1}
        assert first.held_quota() == {}
    finally:
        first.db.close()
        second.db.close()


@pytest.mark.parametrize(
    "mutation,expected",
    [
        ("expired", "PROPOSAL_EXPIRED"),
        ("title", "STALE_PROPOSAL"),
        ("consent_hash", "STALE_PROPOSAL"),
        ("missing_hash", "STALE_PROPOSAL"),
        ("account", "ACCOUNT_MISMATCH"),
        ("mode", "ACCOUNT_MISMATCH"),
        ("metadata", "STALE_PROPOSAL"),
    ],
)
def test_precise_approval_failure_codes_and_zero_writes(service, mutation, expected):
    proposal = proposal_with_test_consent(service)
    if mutation == "expired":
        proposal["expires"] = time.time() - 1
        proposal["hash"] = service.digest(proposal)
        service.store.put("approval", proposal["id"], {"hash": proposal["hash"]})
    elif mutation == "title":
        proposal["title"] = "Changed after preview"
    elif mutation == "consent_hash":
        service.store.put("approval", proposal["id"], {"hash": "different-preview"})
    elif mutation == "missing_hash":
        del proposal["hash"]
    elif mutation == "account":
        service.provider.account = "different-synthetic-account"
    elif mutation == "mode":
        proposal["provider_mode"] = "live"
    elif mutation == "metadata":
        service.provider.data[0].duration_seconds += 1
    service.store.put("proposal", proposal["id"], proposal)
    with pytest.raises(ValueError) as error:
        service.create_playlist(proposal["id"])
    assert not {"create", "insert"} & set(service.provider.calls)
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
    assert error_code(error.value) == expected


@pytest.mark.parametrize(
    "mutation,expected",
    [
        ("expired", "PROPOSAL_EXPIRED"),
        ("title", "STALE_PROPOSAL"),
        ("consent_hash", "STALE_PROPOSAL"),
        ("account", "ACCOUNT_MISMATCH"),
        ("mode", "ACCOUNT_MISMATCH"),
        ("consumed", "APPROVAL_REQUIRED"),
    ],
)
def test_atomic_claim_rechecks_with_precise_codes(service, mutation, expected):
    proposal = proposal_with_test_consent(service)
    operation = {"id": "atomic-test", "account": service.provider.account, "provider_mode": "synthetic"}
    if mutation == "expired":
        proposal["expires"] = time.time() - 1
        proposal["hash"] = service.digest(proposal)
        service.store.put("approval", proposal["id"], {"hash": proposal["hash"]})
    elif mutation == "title":
        proposal["title"] = "Concurrent change after validation"
    elif mutation == "consent_hash":
        service.store.put("approval", proposal["id"], {"hash": "changed"})
    elif mutation == "account":
        operation["account"] = "other-account"
    elif mutation == "mode":
        operation["provider_mode"] = "live"
    elif mutation == "consumed":
        service.store.put("approval", proposal["id"], {"hash": proposal["hash"], "consumed_at": time.time()})
    service.store.put("proposal", proposal["id"], proposal)
    with pytest.raises(ValueError) as error:
        service.store.claim_operation(proposal["id"], operation, proposal["hash"])
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
    assert error_code(error.value) == expected


def test_stale_approval_domain_response_code(service):
    import json

    proposal = proposal_with_test_consent(service)
    service.store.put("approval", proposal["id"], {"hash": "different-preview"})

    @domain_response(service)
    def execute():
        return service.create_playlist(proposal["id"])

    with pytest.raises(ToolError) as error:
        execute()
    assert "create" not in service.provider.calls
    assert json.loads(str(error.value))["error"]["code"] == "STALE_PROPOSAL"


@pytest.mark.parametrize("field,value", [("account", "another-account"), ("provider_mode", "live")])
def test_explicit_consent_scope_cannot_cross_owner_or_mode(service, field, value):
    proposal = proposal_with_test_consent(service)
    service.store.put("approval", proposal["id"], {"hash": proposal["hash"], field: value})
    with pytest.raises(ValueError) as error:
        service.create_playlist(proposal["id"])
    assert error_code(error.value) == "ACCOUNT_MISMATCH"
    assert "create" not in service.provider.calls
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
