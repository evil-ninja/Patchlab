"""Render catalog information without interpreting metadata as Rich markup."""

from rich.console import Console
from rich.table import Table
from rich.text import Text

from patchlab.core.environment import Diagnostic
from patchlab.core.manifest import Challenge
from patchlab.runners.base import RunnerResult, RunnerStatus
from patchlab.storage.progress import ProgressRecord


def render_catalog(challenges: tuple[Challenge, ...]) -> None:
    """Display a deterministic list of challenge summaries."""
    console = Console()
    if not challenges:
        console.print("No challenges found.")
        return
    table = Table("ID", "Title", "Difficulty", "Language", "Tags")
    for challenge in challenges:
        table.add_row(
            Text(challenge.id),
            Text(challenge.title),
            Text(challenge.difficulty),
            Text(challenge.language),
            Text(", ".join(challenge.tags)),
        )
    console.print(table)


def render_challenge(challenge: Challenge) -> None:
    """Display learner-facing metadata for one challenge."""
    console = Console()
    console.print(Text(f"{challenge.id} - {challenge.title}", style="bold"))
    console.print(Text(f"Difficulty: {challenge.difficulty}"))
    console.print(Text(f"Language: {challenge.language}"))
    console.print(Text(f"Estimated time: {challenge.estimated_minutes} minutes"))
    console.print(Text("Hint levels: 1, 2, 3"))
    console.print(Text(f"Tags: {', '.join(challenge.tags)}"))
    console.print(Text(challenge.description))


def render_progress(challenges: tuple[Challenge, ...], records: dict[str, ProgressRecord]) -> None:
    """Display status, attempts and the last check for each bundled challenge."""
    console = Console()
    if not challenges:
        console.print("No challenges found.")
        return
    table = Table("ID", "Status", "Attempts", "Last check (UTC)")
    for challenge in challenges:
        record = records.get(challenge.id, ProgressRecord(challenge.id))
        table.add_row(
            Text(challenge.id),
            Text(record.status.replace("_", " ")),
            str(record.attempts),
            Text(record.last_attempt_at or "-"),
        )
    console.print(table)


def render_evaluation(challenge_id: str, result: RunnerResult) -> None:
    """Display a structured runner result without interpreting output as markup."""
    console = Console()
    labels = {
        RunnerStatus.PASSED: "Completed",
        RunnerStatus.FAILED: "Incomplete — tests failed",
        RunnerStatus.TIMED_OUT: "Timed out",
        RunnerStatus.OUTPUT_LIMIT: "Output limit exceeded",
        RunnerStatus.UNAVAILABLE: "Runner unavailable",
        RunnerStatus.ERROR: "Evaluation setup or runner error",
    }
    console.print(Text(f"{challenge_id}: {labels[result.status]}", style="bold"))
    for content in (result.message, result.stdout, result.stderr):
        if content:
            console.print(Text(content), end="\n")


def render_diagnostics(checks: tuple[Diagnostic, ...]) -> None:
    """Display prerequisite checks and their remediation advice."""
    console = Console()
    for check in checks:
        label = "OK" if check.ok else "FAIL"
        console.print(Text(f"{label}  {check.name}  {check.detail}"))
