"""CLI handler for evaluating a learner workspace."""

import typer

from patchlab.core.catalog import CatalogError, find_challenge, load_catalog
from patchlab.core.evaluator import Evaluator
from patchlab.core.workspace import WorkspaceError, WorkspaceManager
from patchlab.display.terminal import render_evaluation
from patchlab.runners.base import RunnerStatus
from patchlab.runners.docker import DockerRunner
from patchlab.storage.progress import ProgressError, ProgressRepository

_EXIT_CODES = {
    RunnerStatus.PASSED: 0,
    RunnerStatus.FAILED: 1,
    RunnerStatus.TIMED_OUT: 4,
    RunnerStatus.OUTPUT_LIMIT: 4,
    RunnerStatus.UNAVAILABLE: 3,
    RunnerStatus.ERROR: 3,
}


def check_challenge(challenge_id: str) -> None:
    """Run the approved evaluation and report its result."""
    try:
        challenge = find_challenge(load_catalog(), challenge_id)
        workspaces = WorkspaceManager()
        evaluator = Evaluator(
            workspaces, DockerRunner(workspaces), ProgressRepository(workspaces.data_dir)
        )
        result = evaluator.evaluate(challenge)
    except CatalogError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    except WorkspaceError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(5) from exc
    except ProgressError as exc:
        typer.echo(f"Evaluation ran, but progress could not be saved. {exc}", err=True)
        raise typer.Exit(6) from exc
    except Exception as exc:
        typer.echo("Unexpected evaluation error (CHECK-01).", err=True)
        raise typer.Exit(6) from exc
    render_evaluation(challenge.id, result)
    raise typer.Exit(_EXIT_CODES[result.status])
