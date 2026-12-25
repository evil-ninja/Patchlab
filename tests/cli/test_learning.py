"""Test hint and progress commands with isolated application data."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from patchlab.cli import app
from patchlab.core.catalog import bundled_challenge_directory
from patchlab.core.workspace import WorkspaceManager
from patchlab.storage.progress import ProgressRepository


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch) -> Path:
    directory = tmp_path / "data"
    monkeypatch.setattr("patchlab.core.workspace.user_data_path", lambda *args, **kwargs: directory)
    monkeypatch.setattr(
        "patchlab.storage.progress.user_data_path", lambda *args, **kwargs: directory
    )
    return directory


def test_hint_levels_and_errors() -> None:
    runner = CliRunner()
    for level in range(1, 4):
        result = runner.invoke(app, ["hint", "PY-001", "--level", str(level)])
        assert result.exit_code == 0 and result.output.strip()
    assert runner.invoke(app, ["hint", "PY-001", "--level", "0"]).exit_code == 2
    assert runner.invoke(app, ["hint", "PY-001", "--level", "4"]).exit_code == 2
    assert runner.invoke(app, ["hint", "PY-001"]).exit_code == 2
    assert runner.invoke(app, ["hint", "PY-999", "--level", "1"]).exit_code == 2


def test_progress_survives_reset(data_dir: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["progress"])
    assert result.exit_code == 0 and "not started" in result.output
    assert runner.invoke(app, ["start", "PY-001"]).exit_code == 0
    ProgressRepository(data_dir).record_attempt("PY-001", passed=True)
    assert runner.invoke(app, ["reset", "PY-001", "--yes"]).exit_code == 0
    result = runner.invoke(app, ["progress"])
    assert result.exit_code == 0
    assert "PY-001" in result.output and "completed" in result.output
    assert ProgressRepository(data_dir).read_all()["PY-001"].attempts == 1


def test_database_failure_after_start_is_explicit(data_dir: Path) -> None:
    data_dir.mkdir()
    (data_dir / "progress.sqlite3").write_bytes(b"invalid database")
    result = CliRunner().invoke(app, ["start", "PY-001"])
    assert result.exit_code == 6
    assert "Workspace created, but progress could not be saved" in result.output
    assert (data_dir / "workspaces" / "PY-001" / "README.md").exists()
    assert CliRunner().invoke(app, ["progress"]).exit_code == 6


def test_earlier_workspaces_are_recorded_on_progress_or_reset(data_dir: Path) -> None:
    manager = WorkspaceManager(data_dir)
    for challenge_id in ("PY-001", "PY-002"):
        manager.create(challenge_id, bundled_challenge_directory(challenge_id))
    runner = CliRunner()
    assert runner.invoke(app, ["reset", "PY-002", "--yes"]).exit_code == 0
    assert runner.invoke(app, ["progress"]).exit_code == 0
    records = ProgressRepository(data_dir).read_all()
    assert records["PY-001"].status == "in_progress"
    assert records["PY-002"].status == "in_progress"
    assert not (manager.root / "PY-002").exists()


def test_reset_preserves_workspace_if_progress_cannot_be_saved(data_dir: Path) -> None:
    manager = WorkspaceManager(data_dir)
    workspace = manager.create("PY-001", bundled_challenge_directory("PY-001"))
    (data_dir / "progress.sqlite3").write_bytes(b"invalid database")
    result = CliRunner().invoke(app, ["reset", "PY-001", "--yes"])
    assert result.exit_code == 6
    assert "Workspace preserved" in result.output
    assert workspace.exists()
