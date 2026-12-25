"""CLI handlers for progressive hints and local progress."""

from typing import Annotated

import typer

from patchlab.core.catalog import (
    CatalogError,
    bundled_challenge_directory,
    find_challenge,
    load_catalog,
)
from patchlab.core.hints import HintError, read_hint
from patchlab.core.workspace import WorkspaceError, WorkspaceManager
from patchlab.display.terminal import render_progress
from patchlab.storage.progress import ProgressError, ProgressRepository


def show_hint(
    challenge_id: str,
    level: Annotated[int, typer.Option("--level", min=1, max=3, help="Hint level from 1 to 3.")],
) -> None:
    """Show one approved hint for a challenge."""
    try:
        challenge = find_challenge(load_catalog(), challenge_id)
        hint = read_hint(bundled_challenge_directory(challenge.id), level)
    except (CatalogError, HintError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    typer.echo(hint)


def show_progress() -> None:
    """Display local progress for all bundled challenges."""
    try:
        challenges = load_catalog()
        manager = WorkspaceManager()
        repository = ProgressRepository(manager.data_dir)
        records = repository.read_all()
        for challenge in challenges:
            if challenge.id not in records and manager.has_workspace(challenge.id):
                repository.mark_started(challenge.id)
        records = repository.read_all()
    except CatalogError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    except ProgressError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(6) from exc
    except WorkspaceError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(5) from exc
    render_progress(challenges, records)
