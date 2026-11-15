"""Failed tests must not reuse coverage or destroy historical validation evidence."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("validation_under_test", SCRIPTS / "run_validation.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_failed_tests_skip_stale_coverage_and_continue(runner, monkeypatch, tmp_path):
    dispatched = []

    def step(name, command, root):
        dispatched.append(name)
        return {"step": name, "status": "fail" if name == "tests" else "pass"}

    monkeypatch.setattr(runner, "command_step", step)
    report = runner.run(tmp_path)
    assert report["status"] == "fail"
    assert "coverage" not in dispatched
    assert "secrets" in dispatched and "dependencies" in dispatched
    assert next(r for r in report["commands"] if r["step"] == "coverage")["status"] == "skipped"


def test_existing_report_is_preserved_before_any_check(runner, monkeypatch, tmp_path):
    target = tmp_path / "old.json"
    target.write_text('{"historical": true}', encoding="utf8")
    monkeypatch.setattr(sys, "argv", ["run_validation.py", "--output", str(target)])
    monkeypatch.setattr(runner, "run", lambda root: pytest.fail("Must not run before checking output path"))
    with pytest.raises(FileExistsError):
        runner.main()
    assert json.loads(target.read_text(encoding="utf8")) == {"historical": True}


def test_failed_report_is_written_with_nonzero_exit(runner, monkeypatch, tmp_path):
    target = tmp_path / "fresh.json"
    report = {"status": "fail", "commands": []}
    monkeypatch.setattr(sys, "argv", ["run_validation.py", "--output", str(target)])
    monkeypatch.setattr(runner, "run", lambda root: report)
    with pytest.raises(SystemExit) as error:
        runner.main()
    assert error.value.code == 1
    assert json.loads(target.read_text(encoding="utf8")) == report
