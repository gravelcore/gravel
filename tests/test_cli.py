from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from gravel.cli.app import app
from gravel.core.base import Module
from gravel.core.decorator import module
from gravel.core.history import ExecutionHistory
from gravel.core.registry import Registry


@module(
    name="test.cli_echo",
    description="Echo a value for CLI tests",
    tags=["test", "cli"],
)
class CliEcho(Module):
    value: str = "hello"
    fail: bool = False

    def execute(self, ctx) -> dict:
        if self.fail:
            raise RuntimeError("cli boom")
        return {"value": self.value, "dry_run": ctx.dry_run}


runner = CliRunner()


@pytest.fixture(autouse=True)
def _register_cli_echo(monkeypatch: pytest.MonkeyPatch) -> None:
    original_discover = Registry.discover

    def discover_with_cli_echo(self: Registry, *packages: str) -> None:
        original_discover(self, *packages)
        self.register(CliEcho)

    monkeypatch.setattr(Registry, "discover", discover_with_cli_echo)


def test_list_text_output() -> None:
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert "Available Modules" in result.stdout
    assert "test.cli_echo" in result.stdout


def test_list_json_output() -> None:
    result = runner.invoke(app, ["list", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    entries = {entry["name"]: entry for entry in payload}

    assert "test.cli_echo" in entries
    assert entries["test.cli_echo"]["description"] == "Echo a value for CLI tests"
    assert set(entries["test.cli_echo"]) == {
        "name",
        "description",
        "tags",
        "params",
    }
    assert "permissions" not in entries["test.cli_echo"]


def test_info_text_output() -> None:
    result = runner.invoke(app, ["info", "test.cli_echo"])

    assert result.exit_code == 0
    assert "Echo a value for CLI tests" in result.stdout
    assert "value" in result.stdout
    assert "fail" in result.stdout


def test_info_json_output() -> None:
    result = runner.invoke(app, ["info", "test.cli_echo", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)

    assert payload["name"] == "test.cli_echo"
    assert payload["description"] == "Echo a value for CLI tests"
    assert payload["tags"] == ["test", "cli"]
    assert {param["name"] for param in payload["params"]} == {"value", "fail"}


def test_info_missing_module() -> None:
    result = runner.invoke(app, ["info", "test.missing.cli"])

    assert result.exit_code == 1
    assert "not found" in result.stdout


def test_run_success_text_output() -> None:
    result = runner.invoke(
        app,
        ["run", "test.cli_echo", "--param", "value=world"],
    )

    assert result.exit_code == 0
    assert "completed" in result.stdout
    assert "Execution ID" in result.stdout


def test_run_success_json_output() -> None:
    result = runner.invoke(
        app,
        ["run", "test.cli_echo", "--param", "value=world", "--json"],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)

    assert payload["module_name"] == "test.cli_echo"
    assert payload["status"] == "success"
    assert payload["data"] == {"value": "world", "dry_run": False}
    assert payload["params"] == {"value": "world"}
    assert payload["dry_run"] is False


def test_run_error_json_output() -> None:
    result = runner.invoke(
        app,
        ["run", "test.cli_echo", "--param", "fail=true", "--json"],
    )

    assert result.exit_code == 1
    payload = json.loads(result.stdout)

    assert payload["status"] == "error"
    assert payload["data"] is None
    assert payload["error"] == "cli boom"


def test_run_error_text_output() -> None:
    result = runner.invoke(
        app,
        ["run", "test.cli_echo", "--param", "fail=true"],
    )

    assert result.exit_code == 1
    assert "failed" in result.stdout
    assert "cli boom" in result.stdout


def test_run_rejects_invalid_param_format() -> None:
    result = runner.invoke(app, ["run", "test.cli_echo", "--param", "invalid"])

    assert result.exit_code == 1
    assert "Invalid parameter format" in result.stdout


def test_run_dry_run_json_output() -> None:
    result = runner.invoke(
        app,
        ["run", "test.cli_echo", "--dry-run", "--json"],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)

    assert payload["dry_run"] is True
    assert payload["data"]["dry_run"] is True


def test_run_with_log_writes_history(monkeypatch, tmp_path: Path) -> None:
    db_path = tmp_path / "cli-history.db"
    monkeypatch.setenv("GRAVEL_LOG_DB", str(db_path))

    result = runner.invoke(
        app,
        ["run", "test.cli_echo", "--param", "value=logged", "--log", "--json"],
    )

    assert result.exit_code == 0
    rows = ExecutionHistory(db_path).recent()
    assert len(rows) == 1
    assert rows[0]["module_name"] == "test.cli_echo"
    assert rows[0]["data"] == {"value": "logged", "dry_run": False}


def test_run_without_log_does_not_write_history(monkeypatch, tmp_path: Path) -> None:
    db_path = tmp_path / "no-history.db"
    monkeypatch.setenv("GRAVEL_LOG_DB", str(db_path))

    result = runner.invoke(app, ["run", "test.cli_echo", "--json"])

    assert result.exit_code == 0
    assert not db_path.exists()
