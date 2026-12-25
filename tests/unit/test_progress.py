"""Verify local SQLite progress, transactions and path protections."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from patchlab.storage.progress import ProgressError, ProgressRepository


def test_progress_persists_and_preserves_completion(tmp_path: Path) -> None:
    directory = tmp_path / "data"
    repository = ProgressRepository(directory)
    assert repository.read_all() == {}
    repository.mark_started("PY-001")
    repository.record_attempt("PY-001", passed=False)
    repository.record_attempt("PY-001", passed=True)
    completed_at = repository.read_all()["PY-001"].completed_at
    repository.record_attempt("PY-001", passed=False)
    repository.mark_started("PY-001")

    record = ProgressRepository(directory).read_all()["PY-001"]
    assert record.status == "completed"
    assert record.attempts == 3
    assert record.last_attempt_at is not None and record.last_attempt_at.endswith("+00:00")
    assert record.completed_at == completed_at and completed_at is not None


def test_failed_attempt_does_not_complete(tmp_path: Path) -> None:
    repository = ProgressRepository(tmp_path)
    repository.record_attempt("PY-002", passed=False)
    record = repository.read_all()["PY-002"]
    assert record.status == "in_progress"
    assert record.attempts == 1
    assert record.completed_at is None


def test_invalid_values_are_rejected_before_opening_database(tmp_path: Path) -> None:
    directory = tmp_path / "data"
    repository = ProgressRepository(directory)
    with pytest.raises(ProgressError, match="Invalid challenge ID"):
        repository.mark_started("'; DROP TABLE challenge_progress; --")
    with pytest.raises(ProgressError, match="boolean"):
        repository.record_attempt("PY-001", passed=1)
    assert not directory.exists()


def test_unrelated_database_is_not_modified(tmp_path: Path) -> None:
    database = tmp_path / "progress.sqlite3"
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("CREATE TABLE unrelated (value TEXT)")
        connection.execute("INSERT INTO unrelated VALUES (?)", ("keep",))
    with pytest.raises(ProgressError, match="Unrecognized"):
        ProgressRepository(tmp_path).mark_started("PY-001")
    with closing(sqlite3.connect(database)) as connection:
        assert connection.execute("SELECT value FROM unrelated").fetchone() == ("keep",)


def test_unsupported_schema_and_corrupt_database_are_reported(tmp_path: Path) -> None:
    repository = ProgressRepository(tmp_path)
    repository.mark_started("PY-001")
    with closing(sqlite3.connect(repository.path)) as connection, connection:
        connection.execute("PRAGMA user_version = 99")
    with pytest.raises(ProgressError, match="unsupported"):
        repository.read_all()
    corrupt = tmp_path / "other"
    corrupt.mkdir()
    database = corrupt / "progress.sqlite3"
    database.write_bytes(b"not a database")
    with pytest.raises(ProgressError, match="Cannot access"):
        ProgressRepository(corrupt).read_all()
    assert database.read_bytes() == b"not a database"


@pytest.mark.parametrize("suffix", ["", "-journal", "-wal", "-shm"])
def test_linked_database_files_are_refused(tmp_path: Path, suffix: str) -> None:
    sentinel = tmp_path / "sentinel"
    sentinel.write_bytes(b"keep")
    os.link(sentinel, tmp_path / f"progress.sqlite3{suffix}")
    with pytest.raises(ProgressError, match="private regular file"):
        ProgressRepository(tmp_path).read_all()
    assert sentinel.read_bytes() == b"keep"


def test_failed_write_rolls_back(tmp_path: Path) -> None:
    repository = ProgressRepository(tmp_path)
    repository.mark_started("PY-001")
    with closing(sqlite3.connect(repository.path)) as connection, connection:
        connection.execute(
            "CREATE TRIGGER fail_attempt BEFORE UPDATE ON challenge_progress "
            "BEGIN SELECT RAISE(ABORT, 'test failure'); END"
        )
    with pytest.raises(ProgressError, match="test failure"):
        repository.record_attempt("PY-001", passed=True)
    assert repository.read_all()["PY-001"].attempts == 0
