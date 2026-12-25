"""Types shared by restricted challenge runners."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from patchlab.core.manifest import Challenge


class RunnerStatus(StrEnum):
    """Outcomes of a restricted execution attempt."""

    PASSED = "passed"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    OUTPUT_LIMIT = "output_limit"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


@dataclass(frozen=True)
class RunnerResult:
    """Bounded output and outcome from the runner."""

    status: RunnerStatus
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None
    message: str = ""


class Runner(Protocol):
    """Execute a validated bundled challenge in an isolated environment."""

    def run(self, challenge: Challenge) -> RunnerResult:
        """Run only the approved tests for the challenge."""
        ...
