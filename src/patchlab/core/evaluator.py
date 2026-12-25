"""Coordinate trusted execution and local progress recording."""

import logging
import time

from patchlab.core.manifest import Challenge
from patchlab.core.workspace import WorkspaceManager
from patchlab.runners.base import Runner, RunnerResult, RunnerStatus
from patchlab.storage.progress import ProgressRepository

logger = logging.getLogger(__name__)


class Evaluator:
    """Evaluate a workspace using the supplied restricted runner."""

    def __init__(
        self, workspaces: WorkspaceManager, runner: Runner, progress: ProgressRepository
    ) -> None:
        self.workspaces = workspaces
        self.runner = runner
        self.progress = progress

    def evaluate(self, challenge: Challenge) -> RunnerResult:
        """Record executed attempts, preserving completion on subsequent checks."""
        self.workspaces.validate_for_execution(challenge.id)
        started = time.monotonic()
        result = self.runner.run(challenge)
        logger.info(
            "challenge=%s result=%s duration_seconds=%.3f",
            challenge.id,
            result.status.value,
            time.monotonic() - started,
        )
        if result.status in (
            RunnerStatus.PASSED,
            RunnerStatus.FAILED,
            RunnerStatus.TIMED_OUT,
            RunnerStatus.OUTPUT_LIMIT,
        ):
            self.progress.record_attempt(challenge.id, passed=result.status == RunnerStatus.PASSED)
        return result
