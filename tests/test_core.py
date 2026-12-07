import time

import pytest
from pydantic import ValidationError

from youtube_mcp.models import Constraints, channel_ref, duration, rank, video_id
from youtube_mcp.providers import FakeProvider, LiveProvider, ProviderError
from youtube_mcp.service import Service
from youtube_mcp.store import Store


@pytest.fixture
def service():
    return Service(FakeProvider(), Store(":memory:"))


def constraints(**changes):
    return Constraints(
        **{"topic": "python", "total_seconds": 1000, "max_video_seconds": 600, "language": "en", **changes}
    )


def approve(s, p):
    s.store.put("approval", p["id"], {"hash": p["hash"]})


@pytest.mark.parametrize(
    "ref", ["demo0000000", "https://youtu.be/demo0000000", "https://www.youtube.com/watch?v=demo0000000"]
)
def test_video_reference(ref):
    assert video_id(ref) == "demo0000000"


@pytest.mark.parametrize(
    "ref",
    [
        "http://youtu.be/demo0000000",
        "https://evil.test/watch?v=demo0000000",
        "bad",
        "https://youtube.com/playlist?list=abc",
    ],
)
def test_bad_reference(ref):
    with pytest.raises(ValueError):
        video_id(ref)


def test_duration_and_channels():
    assert duration("P1DT2H3M4S") == 93784
    assert channel_ref("https://youtube.com/@demo") == ("forHandle", "@demo")
    assert channel_ref("UC" + "a" * 22)[0] == "id"
    for bad in ["PT0S", "bad"]:
        with pytest.raises(ValueError):
            duration(bad)


def test_rank_and_missing_tags(service):
    rows = rank("Python functions", service.provider.data)
    assert rows[0]["video"]["id"] == "demo0000000"
    assert all(0 <= r["score"] <= 1 for r in rows)
    assert rank("", service.provider.data)[0]["score"] == 0


def test_constraints_validation():
    for change in [{"total_seconds": 0}, {"max_items": 21}, {"language": "English"}]:
        with pytest.raises(ValidationError):
            constraints(**change)


def test_read_and_similarity(service):
    assert "metadata-based" in service.get_video("demo0000000")["summary_basis"]
    assert service.find_similar_videos("demo0000000")[0]["video"]["id"] != "demo0000000"
    assert service.find_similar_channels("@demo")
    with pytest.raises(ValueError, match="unavailable"):
        service.get_video("xxxxxxxxxxx")


def test_library_and_dates(service):
    assert service.recommend_videos()
    report = service.analyze_library(split_at="2026-07-01T00:00:00Z")
    assert report["period_comparison"]["unknown_dates"] == 4
    report = service.analyze_library("playlist", "PLsynthetic01", "2026-07-01T00:00:00Z")
    assert report["period_comparison"]["before"] == 1
    with pytest.raises(ValueError):
        service.analyze_library("watch_history")


def test_preview_strict_bounds_and_unknown_language(service):
    p = service.propose_playlist(constraints())
    assert p["total_seconds"] <= 1000
    assert p["shortfall_seconds"] == 1000 - p["total_seconds"]
    assert all(v["language"] == "en" and v["duration_seconds"] <= 600 for v in p["videos"])
    assert "create" not in service.provider.calls


def test_no_approval_no_write(service):
    p = service.propose_playlist(constraints())
    with pytest.raises(ValueError):
        service.create_playlist(p["id"])
    assert "create" not in service.provider.calls


@pytest.mark.parametrize("mutation", ["expiry", "account", "title"])
def test_approval_bound_to_frozen_preview(service, mutation):
    p = service.propose_playlist(constraints())
    approve(service, p)
    p[{"expiry": "expires", "account": "account", "title": "title"}[mutation]] = (
        time.time() - 1 if mutation == "expiry" else "changed"
    )
    service.store.put("proposal", p["id"], p)
    with pytest.raises(ValueError):
        service.create_playlist(p["id"])
    assert "create" not in service.provider.calls


def test_success_and_idempotence(service):
    p = service.propose_playlist(constraints())
    approve(service, p)
    assert service.create_playlist(p["id"])["status"] == "complete"
    service.create_playlist(p["id"])
    assert service.provider.calls.count("create") == 1


def test_ambiguous_write_never_retried(service):
    p = service.propose_playlist(constraints())
    approve(service, p)

    def fail(*args):
        raise ProviderError("rateLimitExceeded")

    service.provider.insert = fail
    result = service.create_playlist(p["id"])
    assert result["status"] == "needs_reconciliation"
    assert result["attempted_video"]
    assert service.create_playlist(p["id"]) == result
    assert service.provider.calls.count("create") == 1


@pytest.mark.parametrize("workflow", ["preview", "recommend", "similar", "analyze"])
def test_entire_workflow_rejected_before_api(service, workflow):
    service.limits = {"general_units": 0, "search_calls": 0}
    with pytest.raises(ValueError, match="before any provider"):
        {
            "preview": lambda: service.propose_playlist(constraints()),
            "recommend": service.recommend_videos,
            "similar": lambda: service.find_similar_videos("demo0000000"),
            "analyze": service.analyze_library,
        }[workflow]()
    assert service.provider.calls == []


def test_live_derived_policy_gate():
    service = Service(LiveProvider("not-authorized"), Store(":memory:"))
    with pytest.raises(ValueError, match="policy"):
        service.find_similar_videos("demo0000000")
    assert service.store.quota() == {}


def test_persistent_budget_and_delete(tmp_path):
    path = str(tmp_path / "state.sqlite")
    a = Store(path)
    a.reserve({"general_units": 10}, {"general_units": 10})
    b = Store(path)
    with pytest.raises(ValueError):
        b.reserve({"general_units": 1}, {"general_units": 10})
    a.put("cache", "x", {"expires": time.time() - 1, "value": "old"})
    assert a.cached("x") is None
    a.put("proposal", "x", {})
    a.delete_user_data()
    with pytest.raises(ValueError):
        a.get("proposal", "x")


def test_commit_revalidates_and_deduplicates(service):
    original_search = service.provider.search
    service.provider.search = lambda query: original_search(query) * 2
    p = service.propose_playlist(constraints())
    assert len({v["id"] for v in p["videos"]}) == len(p["videos"])
    approve(service, p)
    service.provider.data[0].duration_seconds = 9999
    with pytest.raises(ValueError, match="changed"):
        service.create_playlist(p["id"])
    assert "create" not in service.provider.calls


def test_owner_and_mode_scoping(service):
    p = service.propose_playlist(constraints())
    service.provider.account = "other-account"
    with pytest.raises(ValueError, match="another account"):
        service.owned_record("proposal", p["id"])
    live = Service(LiveProvider("synthetic-account"), service.store)
    with pytest.raises(ValueError, match="another account or provider mode"):
        live.create_playlist(p["id"])


def test_combined_sources_and_duration_bins(service):
    result = service.analyze_library(
        ["likes", "subscriptions", "playlist"], "PLsynthetic01", "2026-07-01T00:00:00Z"
    )
    assert result["sample_size"] == 4
    assert len(result["provenance"]["demo0000000"]) == 3
    assert sum(result["duration_bins"].values()) == 4
    assert result["period_comparison"]["unknown_dates"] == 0
    assert (
        service.recommend_videos(["likes", "subscriptions"])[0]["library_provenance"]["unique_seed_videos"]
        == 4
    )


def test_actual_charge_and_unused_release(service):
    service.propose_playlist(constraints())
    assert service.store.quota() == {"general_units": 2, "search_calls": 2}
    assert service.store.db.execute("SELECT count(*) FROM reservations").fetchone()[0] == 0
    service.get_video("demo0000000")
    assert service.store.quota()["general_units"] == 3


def test_pacific_day_reset_and_per_call_bound(service):
    store = service.store
    day = ["2026-11-08"]
    store.day = lambda: day[0]
    r = store.reserve({"general_units": 1}, {"general_units": 1})
    store.charge(r, "general_units", 1)
    with pytest.raises(ValueError, match="exceeds reserved"):
        store.charge(r, "general_units", 1)
    day[0] = "2026-11-09"
    assert store.quota() == {}
    with pytest.raises(ValueError, match="day changed"):
        store.charge(r, "general_units", 1)
    store.reserve({"general_units": 1}, {"general_units": 1})


def test_durable_operation_and_synthetic_link(service):
    p = service.propose_playlist(constraints())
    approve(service, p)
    result = service.create_playlist(p["id"])
    service.store.db.execute("DELETE FROM state WHERE kind='proposal'")
    service.store.db.commit()
    assert service.owned_record("operation", p["id"])["status"] == "complete"
    assert result["playlist_url"] is None
    assert result["synthetic_reference"].startswith("synthetic://")
    assert result["pending_video_ids"] == []


def test_no_dates_and_duplicate_rank(service):
    result = service.analyze_library("likes", split_at="2026-01-01T00:00:00Z")
    assert result["period_comparison"]["status"] == "insufficient_history"
    assert result["excluded_unavailable_or_unknown_duration_count"] is None
    assert len(rank("python", service.provider.data * 2)) == len(service.provider.data)


def test_held_and_used_quota_distinct(service):
    reservation = service.store.reserve({"general_units": 5}, service.limits)
    assert service.store.held_quota()["general_units"] == 5
    assert service.store.quota() == {}
    service.store.charge(reservation, "general_units", 1)
    assert service.store.held_quota()["general_units"] == 4
    assert service.store.quota()["general_units"] == 1
