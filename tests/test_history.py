from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from gravel import Gravel
from gravel.cli.app import app
from gravel.core.base import Module
from gravel.core.decorator import module
from gravel.core.engine import ExecutionEngine, ExecutionResult
from gravel.core.history import ExecutionHistory, resolve_history_path


def _result(
    execution_id: str = "grv-test",
    *,
    status: str = "success",
    data: dict | None = None,
    error: str | None = None,
    params: dict | None = None,
    dry_run: bool = False,
) -> ExecutionResult:
    return ExecutionResult(
        execution_id=execution_id,
        module_name="test.module",
        status=status,
        data=data,
        error=error,
        duration_ms=12.5,
        params=params or {},
        dry_run=dry_run,
    )


def _register_module(name: str, *, fail: bool = False) -> None:
    @module(name=name, description="Test module")
    class TestModule(Module):
        value: str = "default"

        def execute(self, ctx) -> dict:
            if fail:
                raise RuntimeError("boom")
            return {"value": self.value}

    TestModule.__name__ = f"TestModule_{name.replace('.', '_')}"


def test_record_success(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)

    history.record(
        _result(
            "grv-success",
            data={"ok": True},
            params={"value": "x"},
        )
    )

    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["execution_id"] == "grv-success"
    assert rows[0]["module_name"] == "test.module"
    assert rows[0]["status"] == "success"
    assert rows[0]["data"] == {"ok": True}
    assert rows[0]["error"] is None
    assert rows[0]["params"] == {"value": "x"}
    assert rows[0]["dry_run"] is False


def test_no_database_until_recorded(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    ExecutionHistory(db_path)

    assert not db_path.exists()


def test_engine_does_not_log_by_default(tmp_path: Path) -> None:
    name = "test.no_log"
    _register_module(name)
    db_path = tmp_path / "history.db"
    engine = ExecutionEngine(history=ExecutionHistory(db_path))

    result = engine.execute(name, {"value": "x"})

    assert result.status == "success"
    assert not db_path.exists()


def test_engine_records_when_log_is_true(tmp_path: Path) -> None:
    name = "test.with_log"
    _register_module(name)
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    engine = ExecutionEngine(history=history)

    result = engine.execute(name, {"value": "x"}, log=True)

    assert result.status == "success"
    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["execution_id"] == result.execution_id
    assert rows[0]["data"] == {"value": "x"}
    assert rows[0]["params"] == {"value": "x"}


def test_engine_records_errors(tmp_path: Path) -> None:
    name = "test.error"
    _register_module(name, fail=True)
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    engine = ExecutionEngine(history=history)

    result = engine.execute(name, log=True)

    assert result.status == "error"
    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["status"] == "error"
    assert rows[0]["data"] is None
    assert rows[0]["error"] == "boom"


def test_engine_records_dry_run(tmp_path: Path) -> None:
    name = "test.dry_run"
    _register_module(name)
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    engine = ExecutionEngine(history=history)

    engine.execute(name, dry_run=True, log=True)

    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["dry_run"] is True


def test_instance_log_default_and_per_call_override(tmp_path: Path) -> None:
    name = "test.override"
    _register_module(name)
    db_path = tmp_path / "history.db"
    g = Gravel(auto_discover=False, log=True, log_db=db_path)

    g.execute(name, log=False)
    assert not db_path.exists()

    g.execute(name)
    assert db_path.exists()
    assert len(ExecutionHistory(db_path).recent()) == 1


def test_instance_log_false_and_per_call_true(tmp_path: Path) -> None:
    name = "test.per_call"
    _register_module(name)
    db_path = tmp_path / "history.db"
    g = Gravel(auto_discover=False, log_db=db_path)

    g.execute(name)
    assert not db_path.exists()

    g.execute(name, log=True)
    assert len(ExecutionHistory(db_path).recent()) == 1


def test_non_json_values_are_serialized(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)

    history.record(
        _result(
            "grv-non-json",
            data={"items": {1, 2}},
            params={"obj": object()},
        )
    )

    rows = history.recent()
    assert len(rows) == 1
    assert isinstance(rows[0]["data"]["items"], str)
    assert isinstance(rows[0]["params"]["obj"], str)


def test_duplicate_execution_id_is_ignored(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    result = _result("grv-duplicate", data={"first": True})

    history.record(result)
    history.record(result)

    assert len(history.recent()) == 1


def test_unwritable_database_does_not_raise(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"
    blocker.write_text("not a directory")
    history = ExecutionHistory(blocker / "history.db")

    history.record(_result("grv-unwritable"))


def test_module_not_found_is_not_recorded(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    engine = ExecutionEngine(history=ExecutionHistory(db_path))

    result = engine.execute("test.does_not_exist", log=True)

    assert result.execution_id == ""
    assert not db_path.exists()


def test_env_path_override(monkeypatch, tmp_path: Path) -> None:
    expected = tmp_path / "env-history.db"
    monkeypatch.setenv("GRAVEL_LOG_DB", str(expected))

    assert resolve_history_path() == expected


def test_cli_run_help_contains_log_option() -> None:
    result = CliRunner().invoke(app, ["run", "--help"])

    assert result.exit_code == 0
    assert "--log" in result.stdout
