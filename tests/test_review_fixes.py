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


@pytest.mark.parametrize("field,value", [("account", "another-account"), ("provider_mode", "live")])
def test_explicit_consent_scope_cannot_cross_owner_or_mode(service, field, value):
    proposal = proposal_with_test_consent(service)
    service.store.put("approval", proposal["id"], {"hash": proposal["hash"], field: value})
    with pytest.raises(ValueError) as error:
        service.create_playlist(proposal["id"])
    assert error_code(error.value) == "ACCOUNT_MISMATCH"
    assert "create" not in service.provider.calls
    assert service.store.db.execute("SELECT count(*) FROM state WHERE kind='operation'").fetchone()[0] == 0
