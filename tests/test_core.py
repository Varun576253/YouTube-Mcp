import time

import pytest
from pydantic import ValidationError

from youtube_mcp.models import Constraints, channel_ref, duration, rank, video_id
from youtube_mcp.providers import FakeProvider, LiveProvider, ProviderError
from youtube_mcp.service import Service
from youtube_mcp.store import Store


def constraints(**changes):
    return Constraints(
        **{"topic": "python", "total_seconds": 1000, "max_video_seconds": 600, "language": "en", **changes}
    )


def test_constraints_validation():
    for change in [{"total_seconds": 0}, {"max_items": 21}, {"language": "English"}]:
        with pytest.raises(ValidationError):
            constraints(**change)
