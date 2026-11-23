"""Performance runs must preserve previous evidence and honor an explicit destination."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "benchmark.py"


def test_benchmark_saves_requested_report(tmp_path):
    output = tmp_path / "reports" / "fresh.json"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(output)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text(encoding="utf8"))
    assert report["ranking_100"]["runs"] == 30
    assert report["cached_read"]["runs"] == 30
    assert not (tmp_path / "docs/evidence/performance.json").exists()


def test_benchmark_preserves_existing_evidence(tmp_path):
    output = tmp_path / "old.json"
    original = '{"historical": true}\n'
    output.write_text(original, encoding="utf8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(output)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode != 0
    assert output.read_text(encoding="utf8") == original
