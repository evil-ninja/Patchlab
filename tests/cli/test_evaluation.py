"""Verify check command statuses and error reporting."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from patchlab.cli import app
from patchlab.runners.base import RunnerResult, RunnerStatus
from patchlab.storage.progress import ProgressRepository


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch) -> Path:
    directory = tmp_path / "data"
    monkeypatch.setattr("patchlab.core.workspace.user_data_path", lambda *a, **kw: directory)
    return directory


@pytest.mark.parametrize(
    ("status", "code", "message"),
    [
        (RunnerStatus.PASSED, 0, "Completed"),
        (RunnerStatus.FAILED, 1, "Incomplete"),
        (RunnerStatus.TIMED_OUT, 4, "Timed out"),
        (RunnerStatus.OUTPUT_LIMIT, 4, "Output limit exceeded"),
        (RunnerStatus.UNAVAILABLE, 3, "Runner unavailable"),
        (RunnerStatus.ERROR, 3, "setup or runner error"),
    ],
)
def test_check_statuses(data_dir: Path, monkeypatch, status: RunnerStatus, code: int, message: str):
    class StubRunner:
        def run(self, challenge):
            return RunnerResult(status, stdout="[example] feedback")

    monkeypatch.setattr("patchlab.commands.evaluation.DockerRunner", lambda _: StubRunner())
    cli = CliRunner()
    assert cli.invoke(app, ["start", "PY-001"]).exit_code == 0
    result = cli.invoke(app, ["check", "PY-001"])
    assert result.exit_code == code, result.output
    assert message in result.output and "[example] feedback" in result.output
    record = ProgressRepository(data_dir).read_all()["PY-001"]
    assert record.attempts == int(code in (0, 1, 4))
    assert (record.status == "completed") == (code == 0)


def test_check_rejects_unknown_and_missing_workspace(data_dir: Path) -> None:
    cli = CliRunner()
    assert cli.invoke(app, ["check", "PY-999"]).exit_code == 2
    assert cli.invoke(app, ["check", "../outside"]).exit_code == 2
    result = cli.invoke(app, ["check", "PY-001"])
    assert result.exit_code == 5 and "No workspace" in result.output
    assert not data_dir.exists()


def test_check_reports_progress_write_failure(data_dir: Path, monkeypatch) -> None:
    class StubRunner:
        def run(self, challenge):
            return RunnerResult(RunnerStatus.PASSED)

    monkeypatch.setattr("patchlab.commands.evaluation.DockerRunner", lambda _: StubRunner())
    cli = CliRunner()
    assert cli.invoke(app, ["start", "PY-001"]).exit_code == 0
    (data_dir / "progress.sqlite3").write_bytes(b"invalid database")
    result = cli.invoke(app, ["check", "PY-001"])
    assert result.exit_code == 6 and "progress could not be saved" in result.output


def test_check_reports_unexpected_errors_without_exposing_details(
    data_dir: Path, monkeypatch
) -> None:
    class BrokenRunner:
        def run(self, challenge):
            raise RuntimeError("private details")

    monkeypatch.setattr("patchlab.commands.evaluation.DockerRunner", lambda _: BrokenRunner())
    cli = CliRunner()
    assert cli.invoke(app, ["start", "PY-001"]).exit_code == 0
    result = cli.invoke(app, ["check", "PY-001"])
    assert result.exit_code == 6
    assert "CHECK-01" in result.output and "private details" not in result.output
    assert ProgressRepository(data_dir).read_all()["PY-001"].attempts == 0
