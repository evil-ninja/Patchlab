"""Transactional local progress storage using SQLite."""

import sqlite3
import stat
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from platformdirs import user_data_path

from patchlab.core.manifest import is_challenge_id
from patchlab.core.paths import is_link_or_reparse

_APPLICATION_ID = 0x504C4142
_SCHEMA_VERSION = 1


class ProgressError(ValueError):
    """Local progress could not be safely read or written."""


@dataclass(frozen=True)
class ProgressRecord:
    """A local learning record, with defaults for unstarted challenges."""

    challenge_id: str
    status: str = "not_started"
    attempts: int = 0
    last_attempt_at: str | None = None
    completed_at: str | None = None


class ProgressRepository:
    """Store progress in the application data directory using schema version 1."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = (
            data_dir if data_dir is not None else user_data_path("PatchLab", appauthor=False)
        )
        self.path = self.data_dir / "progress.sqlite3"

    def _validate_paths(self) -> None:
        if is_link_or_reparse(self.data_dir):
            raise ProgressError("Application data directory is a link or junction.")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if is_link_or_reparse(self.data_dir):
            raise ProgressError("Application data directory is a link or junction.")
        for path in (
            self.path,
            *(Path(f"{self.path}{suffix}") for suffix in ("-journal", "-wal", "-shm")),
        ):
            if is_link_or_reparse(path):
                raise ProgressError("Progress database or its sidecar is a link or junction.")
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                raise ProgressError(
                    "Progress database or its sidecar is not a private regular file."
                )

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        try:
            self._validate_paths()
            existed = self.path.exists()
            with closing(sqlite3.connect(self.path)) as connection:
                with connection:
                    connection.execute("BEGIN IMMEDIATE")
                    app_id = connection.execute("PRAGMA application_id").fetchone()[0]
                    version = connection.execute("PRAGMA user_version").fetchone()[0]
                    if not existed and app_id == 0 and version == 0:
                        connection.execute(f"PRAGMA application_id = {_APPLICATION_ID}")
                        connection.execute(
                            """CREATE TABLE challenge_progress (
                                challenge_id TEXT PRIMARY KEY,
                                status TEXT NOT NULL CHECK (status IN
                                    ('not_started', 'in_progress', 'completed')),
                                attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
                                last_attempt_at TEXT,
                                completed_at TEXT
                            )"""
                        )
                        connection.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
                    elif app_id != _APPLICATION_ID or version != _SCHEMA_VERSION:
                        raise ProgressError("Unrecognized or unsupported progress database schema.")
                    yield connection
        except (OSError, sqlite3.Error) as exc:
            raise ProgressError(f"Cannot access the local progress database: {exc}") from exc

    @staticmethod
    def _validate_id(challenge_id: str) -> None:
        if not is_challenge_id(challenge_id):
            raise ProgressError("Invalid challenge ID for progress storage.")

    def mark_started(self, challenge_id: str) -> None:
        """Record a start while preserving previous attempts and completion."""
        self._validate_id(challenge_id)
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO challenge_progress (challenge_id, status) VALUES (?, 'in_progress')
                ON CONFLICT(challenge_id) DO UPDATE SET status = CASE
                    WHEN status = 'not_started' THEN 'in_progress' ELSE status END""",
                (challenge_id,),
            )

    def record_attempt(self, challenge_id: str, *, passed: bool) -> None:
        """Record an evaluation result; completion history survives later attempts."""
        self._validate_id(challenge_id)
        if not isinstance(passed, bool):
            raise ProgressError("Attempt result must be a boolean.")
        timestamp = datetime.now(UTC).isoformat(timespec="seconds")
        status = "completed" if passed else "in_progress"
        completed_at = timestamp if passed else None
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO challenge_progress
                    (challenge_id, status, attempts, last_attempt_at, completed_at)
                    VALUES (?, ?, 1, ?, ?)
                ON CONFLICT(challenge_id) DO UPDATE SET
                    status = CASE WHEN status = 'completed' THEN status ELSE excluded.status END,
                    attempts = attempts + 1,
                    last_attempt_at = excluded.last_attempt_at,
                    completed_at = COALESCE(completed_at, excluded.completed_at)""",
                (challenge_id, status, timestamp, completed_at),
            )

    def read_all(self) -> dict[str, ProgressRecord]:
        """Read stored records; callers can supply defaults for unstarted challenges."""
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT challenge_id, status, attempts, last_attempt_at, completed_at "
                "FROM challenge_progress ORDER BY challenge_id"
            ).fetchall()
        return {row[0]: ProgressRecord(*row) for row in rows}
