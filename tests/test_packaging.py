"""The documented offline editable install must use only the installed lockfile."""

import sys
from pathlib import Path
from zipfile import ZipFile

from hatchling.build import build_editable


def test_editable_build_needs_no_unlocked_helper(monkeypatch, tmp_path):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(root)
    monkeypatch.setitem(sys.modules, "editables", None)
    artifact = build_editable(str(tmp_path))
    with ZipFile(tmp_path / artifact) as wheel:
        paths = [name for name in wheel.namelist() if name.endswith(".pth")]
        assert len(paths) == 1
        assert Path(wheel.read(paths[0]).decode().strip()) == root / "src"
