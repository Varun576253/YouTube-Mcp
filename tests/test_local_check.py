"""Local-check must report unusable environments without needing the MCP SDK."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "local_check.py"
spec = importlib.util.spec_from_file_location("local_check_under_test", SCRIPT)
local_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local_check)


def test_actual_command_success_and_failure(tmp_path):
    good = local_check.command_step("child", [sys.executable, "-c", "print('ready')"], tmp_path)
    assert good["status"] == "pass" and "ready" in good["output_tail"]
    bad = local_check.command_step("child", [sys.executable, "-c", "raise SystemExit(7)"], tmp_path)
    assert bad["status"] == "fail" and bad["returncode"] == 7


def test_missing_executable_is_a_report(tmp_path):
    result = local_check.command_step("child", [str(tmp_path / "missing-program")], tmp_path)
    assert result["status"] == "fail" and result["error_type"] == "FileNotFoundError"


def test_hung_child_is_stopped_and_reported(tmp_path):
    result = local_check.command_step(
        "child", [sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, timeout=0.1
    )
    assert result["status"] == "fail" and result["error_type"] == "TimeoutExpired"


def test_failures_do_not_skip_remaining_steps(monkeypatch, tmp_path):
    calls = []

    def broken(command, **kwargs):
        calls.append(command)
        if len(calls) == 1:
            raise subprocess.TimeoutExpired(command, 180)
        if len(calls) == 2:
            raise FileNotFoundError("private local detail")
        return subprocess.CompletedProcess(command, 1, "broken setup", "")

    def missing_sdk(db):
        raise ModuleNotFoundError("mcp")

    monkeypatch.setattr(local_check.subprocess, "run", broken)
    monkeypatch.setattr(local_check, "smoke", missing_sdk)
    report = local_check.run(tmp_path)
    assert report["status"] == "fail"
    assert [step["step"] for step in report["steps"]] == ["build", "lint", "tests", "knowledge", "stdio"]
    assert report["steps"][-1]["error_type"] == "ModuleNotFoundError"
    assert "private local detail" not in json.dumps(report)
    assert "--no-isolation" in calls[0]


def test_all_steps_must_pass(monkeypatch, tmp_path):
    monkeypatch.setattr(
        local_check.subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 0, "", ""),
    )

    def smoke(db):
        return {"server_start": "pass", "read_only_fetch": "pass"}

    monkeypatch.setattr(local_check, "smoke", smoke)
    assert local_check.run(tmp_path)["status"] == "pass"


def test_cli_saves_failed_report(monkeypatch, tmp_path):
    output = tmp_path / "reports" / "check.json"
    report = {"status": "fail", "steps": [{"step": "build", "status": "fail"}]}
    monkeypatch.setattr(sys, "argv", ["local_check.py", "--output", str(output)])
    monkeypatch.setattr(local_check, "run", lambda root: report)
    with pytest.raises(SystemExit) as error:
        local_check.main()
    assert error.value.code == 1
    assert json.loads(output.read_text(encoding="utf8")) == report


def test_stdio_bootstrap_timeout_produces_failed_report(monkeypatch, tmp_path):
    def child(command, **kwargs):
        if "--smoke-db" in command:
            assert 0 < kwargs["timeout"] <= 60
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(local_check.subprocess, "run", child)
    report = local_check.run(tmp_path)
    assert report["status"] == "fail"
    assert report["steps"][-1] == {"step": "stdio", "status": "fail", "error_type": "TimeoutExpired"}
    assert all(step["status"] == "pass" for step in report["steps"][:-1])
