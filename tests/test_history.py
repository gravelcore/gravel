from __future__ import annotations

import json
import sqlite3
import stat
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from gravel import Gravel
from gravel.cli.app import app
from gravel.core.base import Module
from gravel.core.decorator import module
from gravel.core.engine import ExecutionEngine, ExecutionResult
from gravel.core.history import ExecutionHistory, resolve_history_path
from gravel.core.redact import REDACTED
from gravel.core.registry import Registry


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


def _register_module(name: str, *, fail: bool = False) -> type:
    @module(name=name, description="Test module")
    class TestModule(Module):
        value: str = "default"

        def execute(self, ctx) -> dict:
            if fail:
                raise RuntimeError("boom")
            return {"value": self.value}

    TestModule.__name__ = f"TestModule_{name.replace('.', '_')}"
    return TestModule


def _engine_with(module_cls: type, history: ExecutionHistory | None = None) -> ExecutionEngine:
    registry = Registry()
    registry.register(module_cls)
    return ExecutionEngine(registry=registry, history=history)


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
    module_cls = _register_module(name)
    db_path = tmp_path / "history.db"
    engine = _engine_with(module_cls, ExecutionHistory(db_path))

    result = engine.execute(name, {"value": "x"})

    assert result.status == "success"
    assert not db_path.exists()


def test_engine_records_when_log_is_true(tmp_path: Path) -> None:
    name = "test.with_log"
    module_cls = _register_module(name)
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    engine = _engine_with(module_cls, history)

    result = engine.execute(name, {"value": "x"}, log=True)

    assert result.status == "success"
    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["execution_id"] == result.execution_id
    assert rows[0]["data"] == {"value": "x"}
    assert rows[0]["params"] == {"value": "x"}


def test_engine_records_errors(tmp_path: Path) -> None:
    name = "test.error"
    module_cls = _register_module(name, fail=True)
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    engine = _engine_with(module_cls, history)

    result = engine.execute(name, log=True)

    assert result.status == "error"
    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["status"] == "error"
    assert rows[0]["data"] is None
    assert rows[0]["error"] == "boom"


def test_engine_records_dry_run(tmp_path: Path) -> None:
    name = "test.dry_run"
    module_cls = _register_module(name)
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)
    engine = _engine_with(module_cls, history)

    engine.execute(name, dry_run=True, log=True)

    rows = history.recent()
    assert len(rows) == 1
    assert rows[0]["dry_run"] is True


def test_instance_log_default_and_per_call_override(tmp_path: Path) -> None:
    name = "test.override"
    module_cls = _register_module(name)
    db_path = tmp_path / "history.db"
    g = Gravel(auto_discover=False, log=True, log_db=db_path)
    g.register(module_cls)

    g.execute(name, log=False)
    assert not db_path.exists()

    g.execute(name)
    assert db_path.exists()
    assert len(ExecutionHistory(db_path).recent()) == 1


def test_instance_log_false_and_per_call_true(tmp_path: Path) -> None:
    name = "test.per_call"
    module_cls = _register_module(name)
    db_path = tmp_path / "history.db"
    g = Gravel(auto_discover=False, log_db=db_path)
    g.register(module_cls)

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
            data={"extra": {1, 2}},
            params={"obj": object()},
        )
    )

    rows = history.recent()
    assert len(rows) == 1
    assert isinstance(rows[0]["data"]["extra"], str)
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


PRIVATE_KEY = """-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEAexample
-----END RSA PRIVATE KEY-----"""


def test_create_key_pair_material_is_not_persisted(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)

    history.record(
        _result(
            "grv-key-pair",
            data={
                "key_name": "example",
                "key_fingerprint": "aa:bb:cc",
                "key_material": PRIVATE_KEY,
                "warning": "Save the key_material now",
            },
            params={"key_name": "example"},
        )
    )

    row = history.recent()[0]
    assert row["data"] == {
        "key_name": "example",
        "key_fingerprint": "aa:bb:cc",
        "warning": "Save the key_material now",
    }
    assert "key_material" not in row["data"]

    conn = sqlite3.connect(db_path)
    try:
        stored = conn.execute(
            "SELECT data_json FROM execution_history WHERE execution_id = ?",
            ("grv-key-pair",),
        ).fetchone()[0]
    finally:
        conn.close()

    assert '"key_material":' not in stored
    assert "PRIVATE KEY" not in stored


def test_sensitive_params_are_not_persisted(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)

    history.record(
        _result(
            "grv-sensitive-params",
            params={
                "bucket": "example",
                "data": "raw content",
                "item_json": '{"password": "secret"}',
                "policy_json": '{"Statement": []}',
            },
        )
    )

    assert history.recent()[0]["params"] == {"bucket": "example"}


def test_presigned_urls_are_not_persisted(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)

    history.record(
        _result(
            "grv-presigned",
            data={
                "bucket": "example",
                "url": "https://example.s3.amazonaws.com/key?X-Amz-Signature=secret",
            },
        )
    )

    assert history.recent()[0]["data"] == {"bucket": "example"}


def test_secret_patterns_in_errors_are_redacted(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    history = ExecutionHistory(db_path)

    history.record(
        _result(
            "grv-error-secret",
            status="error",
            error=(
                "failed with AKIAIOSFODNN7EXAMPLE and "
                "https://example.s3.amazonaws.com/key?X-Amz-Signature=deadbeef"
            ),
        )
    )

    error = history.recent()[0]["error"]
    assert "AKIAIOSFODNN7EXAMPLE" not in error
    assert "deadbeef" not in error
    assert REDACTED in error


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_history_files_and_new_directories_are_owner_only(tmp_path: Path) -> None:
    db_path = tmp_path / "private" / "state" / "history.db"
    history = ExecutionHistory(db_path)

    history.record(_result("grv-permissions"))

    assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
    assert stat.S_IMODE(db_path.parent.stat().st_mode) == 0o700


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_existing_default_history_directory_is_tightened(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    db_path = tmp_path / "gravel" / "history.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.parent.chmod(0o755)

    ExecutionHistory(db_path).record(_result("grv-default-directory"))

    assert stat.S_IMODE(db_path.parent.stat().st_mode) == 0o700


def test_legacy_history_rows_are_scrubbed_on_first_use(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE execution_history (
                execution_id TEXT PRIMARY KEY,
                module_name  TEXT NOT NULL,
                status       TEXT NOT NULL,
                data_json    TEXT,
                error        TEXT,
                duration_ms  REAL NOT NULL,
                params_json  TEXT NOT NULL,
                dry_run      INTEGER NOT NULL,
                created_at   TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO execution_history (
                execution_id, module_name, status, data_json, error,
                duration_ms, params_json, dry_run, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "grv-legacy",
                "ec2.create_key_pair",
                "success",
                (
                    '{"key_name": "example", '
                    f'"key_material": {json.dumps(PRIVATE_KEY)}}}'
                ),
                "failed with AKIAIOSFODNN7EXAMPLE",
                1.0,
                '{"key_name": "example", "data": "secret"}',
                0,
                "2026-01-01T00:00:00.000Z",
            ),
        )
        conn.commit()
    finally:
        conn.close()

    history = ExecutionHistory(db_path)
    row = history.recent()[0]

    assert row["data"] == {"key_name": "example"}
    assert row["params"] == {"key_name": "example"}
    assert "AKIAIOSFODNN7EXAMPLE" not in row["error"]

    conn = sqlite3.connect(db_path)
    try:
        stored = conn.execute(
            "SELECT data_json, params_json, error FROM execution_history"
        ).fetchone()
        version = conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()

    assert "PRIVATE KEY" not in stored[0]
    assert "secret" not in stored[1]
    assert "AKIAIOSFODNN7EXAMPLE" not in stored[2]
    assert version == 1

    # VACUUM + secure_delete should also remove old values from free pages.
    raw_db = db_path.read_bytes()
    assert b"PRIVATE KEY" not in raw_db
    assert b"AKIAIOSFODNN7EXAMPLE" not in raw_db


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_symlinked_history_path_is_refused(tmp_path: Path) -> None:
    target = tmp_path / "target.db"
    conn = sqlite3.connect(target)
    try:
        conn.execute("CREATE TABLE scratch (id INTEGER)")
    finally:
        conn.close()

    link = tmp_path / "history.db"
    link.symlink_to(target)

    ExecutionHistory(link).record(_result("grv-symlink"))

    conn = sqlite3.connect(target)
    try:
        table = conn.execute(
            "SELECT name FROM sqlite_master WHERE name = 'execution_history'"
        ).fetchone()
    finally:
        conn.close()

    assert table is None


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_existing_history_file_permissions_are_tightened(tmp_path: Path) -> None:
    db_path = tmp_path / "history.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("CREATE TABLE scratch (id INTEGER)")
    finally:
        conn.close()
    db_path.chmod(0o644)

    ExecutionHistory(db_path).record(_result("grv-tighten"))

    assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
