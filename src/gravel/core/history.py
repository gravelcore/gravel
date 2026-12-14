from __future__ import annotations

import json
import logging
import os
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING, Any

from gravel.core.redact import sanitize_for_history, sanitize_text

if TYPE_CHECKING:
    from gravel.core.engine import ExecutionResult


logger = logging.getLogger("gravel.history")


_SCHEMA_VERSION = 1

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
            data_json = (
                None
                if result.data is None
                else _json_dumps(sanitize_for_history(result.data))
            )
            params_json = _json_dumps(sanitize_for_history(result.params))
            error = sanitize_text(result.error) if result.error is not None else None

            conn = self._connect()
            try:
                self._ensure_schema(conn)
                self._secure_files()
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
                        error,
                        result.duration_ms,
                        params_json,
                        int(result.dry_run),
                    ),
                )
                conn.commit()
                self._secure_files()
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
            self._secure_files()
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
                "data": sanitize_for_history(_json_loads(row["data_json"])),
                "error": sanitize_text(row["error"]) if row["error"] is not None else None,
                "duration_ms": row["duration_ms"],
                "params": sanitize_for_history(_json_loads(row["params_json"])),
                "dry_run": bool(row["dry_run"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def _connect(self) -> sqlite3.Connection:
        if self._db_path.is_symlink():
            raise OSError(
                f"Refusing to use symlinked history database: {self._db_path}"
            )
        self._prepare_directory()
        conn = sqlite3.connect(self._db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA secure_delete=ON")
        self._secure_files()
        return conn

    def _prepare_directory(self) -> None:
        parent = self._db_path.parent
        missing: list[Path] = []
        current = parent
        while not current.exists() and current != current.parent:
            missing.append(current)
            current = current.parent

        parent.mkdir(parents=True, exist_ok=True)

        # Tighten an existing default directory too. Never chmod an arbitrary
        # parent supplied through GRAVEL_LOG_DB: it may be a shared directory.
        # Use lexical comparison and skip symlinks so chmod cannot affect a
        # directory outside the Gravel state path.
        if (
            self._db_path.absolute() == default_history_path().absolute()
            and parent not in missing
            and not parent.is_symlink()
        ):
            missing.append(parent)

        for directory in missing:
            try:
                directory.chmod(0o700)
            except OSError as exc:
                logger.warning(
                    "Could not restrict permissions on '%s': %s", directory, exc
                )

    def _secure_files(self) -> None:
        paths = [
            self._db_path,
            self._db_path.with_name(f"{self._db_path.name}-wal"),
            self._db_path.with_name(f"{self._db_path.name}-shm"),
        ]
        for path in paths:
            try:
                if path.exists() and not path.is_symlink():
                    path.chmod(0o600)
            except OSError as exc:
                logger.warning(
                    "Could not restrict permissions on '%s': %s", path, exc
                )

    @staticmethod
    def _ensure_schema(conn: sqlite3.Connection) -> None:
        conn.executescript(_SCHEMA)
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < _SCHEMA_VERSION:
            _scrub_legacy_rows(conn)
            conn.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
            conn.commit()
            _compact_history(conn)


def _compact_history(conn: sqlite3.Connection) -> None:
    """Rebuild the database and truncate the WAL after scrubbing old rows."""
    try:
        conn.execute("VACUUM")
        conn.commit()
    except sqlite3.Error as exc:
        logger.warning("Could not compact history database: %s", exc)

    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.Error as exc:
        logger.warning("Could not truncate history WAL: %s", exc)


def _scrub_legacy_rows(conn: sqlite3.Connection) -> None:
    """Remove sensitive fields from records written by older Gravel versions."""
    rows = conn.execute(
        """
        SELECT execution_id, data_json, params_json, error
        FROM execution_history
        """
    ).fetchall()

    for row in rows:
        data = _json_loads(row["data_json"])
        params = _json_loads(row["params_json"]) or {}
        error = row["error"]

        conn.execute(
            """
            UPDATE execution_history
            SET data_json = ?, params_json = ?, error = ?
            WHERE execution_id = ?
            """,
            (
                None if data is None else _json_dumps(sanitize_for_history(data)),
                _json_dumps(sanitize_for_history(params)),
                sanitize_text(error) if error is not None else None,
                row["execution_id"],
            ),
        )


def _json_dumps(value: Any) -> str:
    return json.dumps(value, default=str, ensure_ascii=False)


def _json_loads(value: str | None) -> Any:
    return None if value is None else json.loads(value)
