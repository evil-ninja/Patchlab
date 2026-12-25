"""Test workspace commands using isolated application data."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from patchlab.cli import app


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch) -> Path:
    path = tmp_path / "data"
    monkeypatch.setattr("patchlab.core.workspace.user_data_path", lambda *args, **kwargs: path)
    return path


def test_start_all_bundled_challenges(data_dir: Path) -> None:
    runner = CliRunner()
    for number in range(1, 6):
        challenge_id = f"PY-{number:03}"
        result = runner.invoke(app, ["start", challenge_id])
        assert result.exit_code == 0, result.output
        workspace = data_dir / "workspaces" / challenge_id
        assert (workspace / "README.md").is_file()
        assert len(list(workspace.iterdir())) >= 2
        assert not (workspace / "challenge.toml").exists()
        assert not (workspace / "tests").exists()
        assert not (workspace / "reference").exists()


def test_start_preserves_edits_and_reset_requires_confirmation(data_dir: Path) -> None:
    runner = CliRunner()
    assert runner.invoke(app, ["start", "PY-001"]).exit_code == 0
    workspace = data_dir / "workspaces" / "PY-001"
    edited = workspace / "calculator.py"
    edited.write_text("learner edits", encoding="utf-8")
    result = runner.invoke(app, ["start", "PY-001"])
    assert result.exit_code == 5
    assert edited.read_text(encoding="utf-8") == "learner edits"
    result = runner.invoke(app, ["reset", "PY-001"], input="n\n")
    assert result.exit_code == 0
    assert str(workspace) in result.output
    assert edited.exists()
    result = runner.invoke(app, ["reset", "PY-001"], input="y\n")
    assert result.exit_code == 0
    assert not workspace.exists()


def test_yes_and_invalid_ids(data_dir: Path) -> None:
    runner = CliRunner()
    assert runner.invoke(app, ["start", "PY-002"]).exit_code == 0
    assert runner.invoke(app, ["reset", "PY-002", "--yes"]).exit_code == 0
    assert runner.invoke(app, ["reset", "PY-002", "--yes"]).exit_code == 5
    assert runner.invoke(app, ["start", "PY-999"]).exit_code == 2
    assert runner.invoke(app, ["reset", "../outside", "--yes"]).exit_code == 2
