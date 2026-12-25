"""Test evaluation coordination without executing learner code on the host."""

import logging
from pathlib import Path

import pytest

from patchlab.core.catalog import bundled_challenge_directory, load_catalog
from patchlab.core.evaluator import Evaluator
from patchlab.core.manifest import Challenge
from patchlab.core.workspace import WorkspaceError, WorkspaceManager
from patchlab.runners.base import RunnerResult, RunnerStatus
from patchlab.storage.progress import ProgressRepository


class StubRunner:
    def __init__(self, status: RunnerStatus) -> None:
        self.status = status
        self.calls = 0

    def run(self, challenge: Challenge) -> RunnerResult:
        self.calls += 1
        return RunnerResult(self.status, stdout="test output")


@pytest.mark.parametrize(
    ("status", "attempts", "record_status"),
    [
        (RunnerStatus.PASSED, 1, "completed"),
        (RunnerStatus.FAILED, 1, "in_progress"),
        (RunnerStatus.TIMED_OUT, 1, "in_progress"),
        (RunnerStatus.OUTPUT_LIMIT, 1, "in_progress"),
        (RunnerStatus.UNAVAILABLE, 0, None),
        (RunnerStatus.ERROR, 0, None),
    ],
)
def test_records_only_execution_attempts(
    tmp_path: Path, status: RunnerStatus, attempts: int, record_status: str | None
) -> None:
    workspaces = WorkspaceManager(tmp_path / "data")
    workspaces.create("PY-001", bundled_challenge_directory("PY-001"))
    progress = ProgressRepository(workspaces.data_dir)
    runner = StubRunner(status)
    result = Evaluator(workspaces, runner, progress).evaluate(load_catalog()[0])
    assert result.status == status and runner.calls == 1
    record = progress.read_all().get("PY-001")
    assert (record.attempts if record else 0) == attempts
    assert (record.status if record else None) == record_status


def test_missing_workspace_does_not_run_or_record(tmp_path: Path) -> None:
    workspaces = WorkspaceManager(tmp_path / "data")
    runner = StubRunner(RunnerStatus.PASSED)
    with pytest.raises(WorkspaceError, match="No workspace"):
        Evaluator(workspaces, runner, ProgressRepository(workspaces.data_dir)).evaluate(
            load_catalog()[0]
        )
    assert runner.calls == 0
    assert not workspaces.data_dir.exists()


def test_repeated_checks_preserve_completion(tmp_path: Path) -> None:
    workspaces = WorkspaceManager(tmp_path / "data")
    workspaces.create("PY-001", bundled_challenge_directory("PY-001"))
    progress = ProgressRepository(workspaces.data_dir)
    runner = StubRunner(RunnerStatus.FAILED)
    evaluator = Evaluator(workspaces, runner, progress)
    challenge = load_catalog()[0]
    evaluator.evaluate(challenge)
    runner.status = RunnerStatus.PASSED
    evaluator.evaluate(challenge)
    runner.status = RunnerStatus.FAILED
    evaluator.evaluate(challenge)
    records = progress.read_all()
    assert len(records) == 1
    assert records["PY-001"].attempts == 3
    assert records["PY-001"].status == "completed"
    assert records["PY-001"].completed_at is not None


def test_evaluation_logs_only_result_metadata(tmp_path: Path, caplog) -> None:
    workspaces = WorkspaceManager(tmp_path / "data")
    workspaces.create("PY-001", bundled_challenge_directory("PY-001"))
    runner = StubRunner(RunnerStatus.FAILED)
    with caplog.at_level(logging.INFO, logger="patchlab.core.evaluator"):
        Evaluator(workspaces, runner, ProgressRepository(workspaces.data_dir)).evaluate(
            load_catalog()[0]
        )
    assert "challenge=PY-001 result=failed duration_seconds=" in caplog.text
    assert "test output" not in caplog.text
