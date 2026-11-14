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
