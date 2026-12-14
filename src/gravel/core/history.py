from __future__ import annotations

import json
import logging
import os
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from gravel.core.engine import ExecutionResult


logger = logging.getLogger("gravel.history")


_SCHEMA = """
CREATE TABLE IF NOT EXISTS execution_history (
    execution_id TEXT PRIMARY KEY,
    module_name  TEXT NOT NULL,
    status       TEXT NOT NULL,
    data_json    TEXT,
    error        TEXT,
    duration_ms  REAL NOT NULL,
    params_json  TEXT NOT NULL,
    dry_run      INTEGER NOT NULL CHECK (dry_run IN (0, 1)),
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_execution_history_created_at
    ON execution_history(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_execution_history_module
    ON execution_history(module_name, created_at DESC);
"""


def default_history_path() -> Path:
    """Return the default SQLite history path for the current user."""
    state_home = os.environ.get("XDG_STATE_HOME")
    base = Path(state_home).expanduser() if state_home else Path.home() / ".local" / "state"
    return base / "gravel" / "history.db"


def resolve_history_path(db_path: str | Path | None = None) -> Path:
    """Resolve an explicit path, the environment override, or the default path."""
    return Path(
        db_path or os.environ.get("GRAVEL_LOG_DB") or default_history_path()
    ).expanduser()


class ExecutionHistory:
    """Persist and query execution results in a local SQLite database."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path).expanduser()

    @property
    def db_path(self) -> Path:
        return self._db_path

    def record(self, result: ExecutionResult) -> None:
        """Write one execution result. Never raises into the caller."""
        try:
            data_json = None if result.data is None else _json_dumps(result.data)
            params_json = _json_dumps(result.params)

            conn = self._connect()
            try:
                self._ensure_schema(conn)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO execution_history (
                        execution_id,
                        module_name,
                        status,
                        data_json,
                        error,
                        duration_ms,
                        params_json,
                        dry_run
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        result.execution_id,
                        result.module_name,
                        result.status,
                        data_json,
                        result.error,
                        result.duration_ms,
                        params_json,
                        int(result.dry_run),
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception as exc:  # noqa: BLE001 - history must never break execution
            logger.warning(
                "Failed to record execution '%s': %s",
                getattr(result, "execution_id", "?"),
                exc,
            )

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return the most recent execution records, newest first."""
        if limit <= 0:
            return []

        conn = self._connect()
        try:
            self._ensure_schema(conn)
            rows = conn.execute(
                """
                SELECT
                    execution_id,
                    module_name,
                    status,
                    data_json,
                    error,
                    duration_ms,
                    params_json,
                    dry_run,
                    created_at
                FROM execution_history
                ORDER BY created_at DESC, rowid DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        finally:
            conn.close()

        return [
            {
                "execution_id": row["execution_id"],
                "module_name": row["module_name"],
                "status": row["status"],
                "data": _json_loads(row["data_json"]),
                "error": row["error"],
                "duration_ms": row["duration_ms"],
                "params": _json_loads(row["params_json"]),
                "dry_run": bool(row["dry_run"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def _connect(self) -> sqlite3.Connection:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    @staticmethod
    def _ensure_schema(conn: sqlite3.Connection) -> None:
        conn.executescript(_SCHEMA)


def _json_dumps(value: Any) -> str:
    return json.dumps(value, default=str, ensure_ascii=False)


def _json_loads(value: str | None) -> Any:
    return None if value is None else json.loads(value)
