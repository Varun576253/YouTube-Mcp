"""Reproducible 30-run local fixture performance measurement, no network."""

import argparse
import json
import platform
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

from youtube_mcp.models import rank
from youtube_mcp.providers import FakeProvider
from youtube_mcp.service import Service
from youtube_mcp.store import Store

provider = FakeProvider()
videos = [
    provider.data[i % len(provider.data)].model_copy(update={"id": f"bench{i:06d}"}) for i in range(100)
]
service = Service(provider, Store(":memory:"))
service.get_video("demo0000000")


def measure(call):
    elapsed = []
    for _ in range(30):
        start = time.perf_counter()
        call()
        elapsed.append(time.perf_counter() - start)
    return {"runs": 30, "p95_seconds": sorted(elapsed)[28], "median_seconds": statistics.median(elapsed)}


report = {
    "environment": {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "processor": platform.processor(),
        "storage": "SQLite in-memory fixture",
    },
    "ranking_100": measure(lambda: rank("python functions tutorial", videos)),
    "cached_read": measure(lambda: service.get_video("demo0000000")),
}
assert report["ranking_100"]["p95_seconds"] < 2
assert report["cached_read"]["p95_seconds"] < 1
parser = argparse.ArgumentParser(description=__doc__)
stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")
parser.add_argument("--output", type=Path, default=Path("docs/evidence") / f"performance_{stamp}.json")
path = parser.parse_args().output
path.parent.mkdir(parents=True, exist_ok=True)
with path.open("x", encoding="utf8") as stream:
    json.dump(report, stream, indent=2)
    stream.write("\n")
print(json.dumps(report, indent=2))
print(f"Report: {path}")
