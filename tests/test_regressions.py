"""Regression cases discovered during the 2026-11-09 requirements audit."""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from youtube_mcp.models import Constraints, channel_ref, rank, video_id
from youtube_mcp.providers import FakeProvider
from youtube_mcp.service import Service
from youtube_mcp.store import Store


def test_existing_reservation_observes_cross_connection_quota_stop(tmp_path):
    first = Store(str(tmp_path / "quota.sqlite"))
    second = Store(str(tmp_path / "quota.sqlite"))
    try:
        reservation = first.reserve({"general_units": 2}, {"general_units": 10})
        first.charge(reservation, "general_units", 1)
        second.block_quota()
        with pytest.raises(ValueError, match="Upstream quota exhausted"):
            first.charge(reservation, "general_units", 1)
        assert first.quota() == {"general_units": 1}
        assert first.held_quota() == {"general_units": 1}
        first.release(reservation)
        assert first.held_quota() == {}
    finally:
        first.db.close()
        second.db.close()


@pytest.fixture
def service():
    return Service(FakeProvider(), Store(":memory:"))


def preview(service, **changes):
    return service.propose_playlist(
        Constraints(
            **{
                "topic": "python",
                "total_seconds": 7200,
                "max_video_seconds": 1200,
                "language": "en",
                **changes,
            }
        )
    )


def consent(service, p):
    # Synthetic test double only. This is not a recorded human approval.
    service.store.put("approval", p["id"], {"hash": p["hash"]})


def test_unknown_duration_and_live_are_visible_but_not_selected(service):
    service.provider.data[0].duration_seconds = None
    service.provider.data[1].live_status = "live"
    report = service.analyze_library()
    assert report["unknown_duration_count_in_accepted_sample"] == 1
    assert report["known_duration_count"] == 3
    assert sum(report["duration_bins"].values()) == 4
    p = preview(service)
    assert all(v["id"] not in {"demo0000000", "demo0000001"} for v in p["videos"])


def test_period_half_open_zero_baseline_and_publication(service):
    periods = [
        {"start": "2026-01-01T00:00:00Z", "end": "2026-06-01T00:00:00Z"},
        {"start": "2026-06-01T00:00:00Z", "end": "2026-07-01T00:00:00Z"},
    ]
    report = service.analyze_library("playlist", "PLsynthetic01", periods=periods)
    assert report["period_comparison"]["counts"] == [0, 1]
    assert report["period_comparison"]["percentage_change"] is None
    assert report["period_comparison"]["absolute_change"] == 1
    published = service.analyze_library("likes", split_at="2026-03-01T00:00:00Z", time_basis="published")
    assert published["period_comparison"]["before"] == 2
    assert "publication" in published["timestamp_basis"]
    assert (
        service.analyze_library(time_basis="snapshot", periods=periods)["period_comparison"]["status"]
        == "insufficient_history"
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"split_at": "2026-01-01"},
        {"time_basis": "watch_time"},
        {"periods": [{"start": "2026-01-01", "end": "2026-02-01"}] * 2},
        {"periods": [{"start": "2026-01-01Z", "end": "2026-02-01Z"}]},
    ],
)
def test_invalid_periods_zero_calls(service, kwargs):
    with pytest.raises((ValueError, KeyError)):
        service.analyze_library(**kwargs)
    assert service.provider.calls == []


def test_channel_source_sample_and_tie_order(service):
    rows = service.find_similar_channels("@demo")
    assert "uploads" in service.provider.calls
    assert all(r["source_sample_size"] == 3 and r["url"].startswith("https://") for r in rows)
    assert rank("", service.provider.data) == rank("", list(reversed(service.provider.data)))


def test_equal_source_weights_and_known_opt_in(service):
    rows = service.recommend_videos(["likes", "subscriptions"], include_known=True)
    assert all(set(r["source_scores"]) == {"likes", "subscriptions"} for r in rows)
    assert all(r["library_provenance"]["weights"] == {"likes": 0.5, "subscriptions": 0.5} for r in rows)
    assert any(r["video"]["id"] == "demo0000000" for r in rows)


def test_minimum_fill_refused_without_write(service):
    with pytest.raises(ValueError, match="minimum fill"):
        preview(service, min_total_seconds=7000)
    with pytest.raises(ValueError, match="Minimum fill"):
        preview(service, min_total_seconds=8000)
    assert "create" not in service.provider.calls


def test_cache_is_profile_scoped_and_has_no_second_charge(service):
    first = service.get_video("demo0000000")
    usage = service.store.quota()
    assert service.get_video("demo0000000")["cache"] == "hit"
    assert service.store.quota() == usage
    assert first["expires_at"] > first["fetched_at"]
    service.provider.account = "another"
    assert "cache" not in service.get_video("demo0000000")


def test_delete_only_selected_account(service):
    p = preview(service)
    consent(service, p)
    service.store.put(
        "cache", "another", {"account": "other", "expires": time.time() + 100, "value": "retained"}
    )
    service.store.delete_user_data("synthetic-account")
    with pytest.raises(ValueError):
        service.store.get("approval", p["id"])
    assert service.store.cached("another") == "retained"


def test_replay_after_expiry_and_consumed_approval(service):
    p = preview(service)
    consent(service, p)
    operation = service.create_playlist(p["id"], "client-operation-1")
    assert operation["status"] == "complete"
    assert service.store.get("approval", p["id"])["consumed_at"]
    p["expires"] = 0
    service.store.put("proposal", p["id"], p)
    assert service.create_playlist(p["id"], "client-operation-1") == operation
    assert service.provider.calls.count("create") == 1


def test_second_operation_cannot_reuse_approval(service):
    p = preview(service)
    consent(service, p)
    service.create_playlist(p["id"], "one")
    with pytest.raises(ValueError, match="consumed"):
        service.create_playlist(p["id"], "two")
    assert service.provider.calls.count("create") == 1


def test_rejected_proposal_cannot_write(service):
    p = preview(service)
    consent(service, p)
    service.store.put("rejection", p["id"], {"account": "synthetic-account"})
    with pytest.raises(ValueError, match="rejected"):
        service.create_playlist(p["id"])
    assert "create" not in service.provider.calls


def test_partial_progress_and_actual_created_playlist_analysis(service):
    p = preview(service)
    consent(service, p)
    insert = service.provider.insert
    count = [0]

    def fail_second(*args):
        count[0] += 1
        if count[0] == 2:
            raise TimeoutError("ambiguous")
        insert(*args)

    service.provider.insert = fail_second
    operation = service.create_playlist(p["id"])
    assert len(operation["inserted"]) == 1
    assert operation["failed_or_ambiguous_video_ids"] == [p["videos"][1]["id"]]
    assert operation["status"] == "needs_reconciliation"
    assert service.analyze_library("playlist", operation["playlist_id"])["sample_size"] == 1
    assert service.create_playlist(p["id"]) == operation


def test_concurrent_reservations_cannot_overspend(tmp_path):
    path = str(tmp_path / "quota.sqlite")
    Store(path)

    def reserve(_):
        store = Store(path)
        try:
            return store.reserve({"general_units": 6}, {"general_units": 10})
        except ValueError:
            return None
        finally:
            store.db.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(r is not None for r in pool.map(reserve, range(4))) == 1


def test_deadline_blocks_dispatch(service):
    service.deadline.set(time.monotonic() - 1)
    with pytest.raises(TimeoutError):
        service.charge("general_units", 1)
    assert service.provider.calls == []


@pytest.mark.parametrize(
    "ref",
    ["https://attacker@youtube.com/watch?v=demo0000000", "https://youtube.com:8443/watch?v=demo0000000"],
)
def test_credential_or_port_urls_rejected(ref):
    with pytest.raises(ValueError):
        video_id(ref)


def test_custom_channel_url_rejected(service):
    with pytest.raises(ValueError):
        channel_ref("https://youtube.com/c/ambiguous")
    assert service.provider.calls == []


@pytest.mark.parametrize(
    "method,args",
    [
        ("find_similar_videos", ("demo0000000", 0)),
        ("find_similar_videos", ("xxxxxxxxxxx",)),
        ("find_similar_channels", ("@demo", 21)),
        ("recommend_videos", ("likes", None, 21)),
        ("analyze_library", ([],)),
        ("analyze_library", (["likes", "likes"],)),
        ("analyze_library", ("playlist", "bad")),
    ],
)
def test_invalid_workflow_inputs(service, method, args):
    with pytest.raises(ValueError):
        getattr(service, method)(*args)


def test_empty_library_and_no_candidates(service):
    service.provider.data = []
    assert service.recommend_videos() == []
    assert service.analyze_library()["mean_duration_seconds"] is None
    with pytest.raises(ValueError, match="No candidates"):
        preview(service)
    with pytest.raises(ValueError):
        preview(service, topic="", seed_reference="xxxxxxxxxxx")


def test_seed_proposal_and_invalid_title(service):
    p = preview(service, topic="", seed_reference="demo0000000")
    assert p["videos"]
    with pytest.raises(ValueError, match="title"):
        service.propose_playlist(Constraints(topic="python", total_seconds=500, max_video_seconds=300), "")


def test_overlap_periods_and_nonzero_baseline(service):
    periods = [
        {"start": "2026-06-01T00:00:00Z", "end": "2026-08-01T00:00:00Z"},
        {"start": "2026-07-01T00:00:00Z", "end": "2026-09-01T00:00:00Z"},
    ]
    with pytest.raises(ValueError, match="nonoverlapping"):
        service.analyze_library(periods=periods)
    periods[0]["end"] = periods[1]["start"]
    report = service.analyze_library("playlist", "PLsynthetic01", periods=periods)
    assert report["period_comparison"]["percentage_change"] == 100
    assert report["trends"]["month_counts_utc"]["2026-06"] == 1


@pytest.mark.parametrize("config", ['{"read_unit": 0}', '{"new": 1}', '{"write_unit": true}'])
def test_invalid_quota_cost_configuration(monkeypatch, config):
    monkeypatch.setenv("YOUTUBE_MCP_COST_MAP", config)
    with pytest.raises(ValueError):
        Service(FakeProvider(), Store(":memory:"))


def test_operation_collision_and_cross_account(service):
    p = preview(service)
    consent(service, p)
    service.create_playlist(p["id"], "stable")
    with pytest.raises(ValueError, match="another proposal"):
        service.create_playlist("different", "stable")
    service.provider.account = "other"
    with pytest.raises(ValueError, match="another account"):
        service.create_playlist(p["id"], "stable")
    with pytest.raises(ValueError, match="identifier"):
        service.create_playlist(p["id"], "bad/identifier")


def test_create_failure_before_playlist_id_is_durable(service):
    p = preview(service)
    consent(service, p)

    def fail(title):
        raise TimeoutError("uncertain creation")

    service.provider.create = fail
    result = service.create_playlist(p["id"])
    assert result["status"] == "needs_reconciliation" and result["playlist_id"] is None
    assert result["failed_or_ambiguous_video_ids"] == []
    assert service.create_playlist(p["id"]) == result


def test_synthetic_unknown_playlist_and_channel_are_not_invented(service):
    from youtube_mcp.providers import ProviderError

    with pytest.raises(ProviderError, match="playlistNotFound"):
        service.analyze_library("playlist", "PLnonexistent")
    with pytest.raises(ProviderError, match="Channel unavailable"):
        service.find_similar_channels("@unknown")


def test_crash_intent_requires_reconciliation_without_replay(service):
    operation = {
        "id": "crashed",
        "proposal_id": "lost-preview",
        "account": "synthetic-account",
        "provider_mode": "synthetic",
        "status": "creating",
        "started_at": time.time() - 61,
        "playlist_id": None,
        "inserted": [],
        "attempted_video": "demo0000000",
    }
    service.store.put("operation", "crashed", operation)
    result = service.create_playlist("lost-preview", "crashed")
    assert result["status"] == "needs_reconciliation"
    assert "Inspect the account" in result["message"]
    assert service.provider.calls == []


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
