"""CLI handlers for creating and resetting learner workspaces."""

from typing import Annotated

import typer

from patchlab.core.catalog import (
    CatalogError,
    bundled_challenge_directory,
    find_challenge,
    load_catalog,
)
from patchlab.core.workspace import WorkspaceError, WorkspaceManager
from patchlab.storage.progress import ProgressError, ProgressRepository


def start_workspace(challenge_id: str) -> None:
    """Create a learner workspace without overwriting existing work."""
    try:
        challenge = find_challenge(load_catalog(), challenge_id)
        directory = bundled_challenge_directory(challenge.id)
        manager = WorkspaceManager()
        path = manager.create(challenge.id, directory)
    except CatalogError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    except WorkspaceError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(5) from exc
    typer.echo(f"Workspace for {challenge.id}: {path}")
    try:
        ProgressRepository(manager.data_dir).mark_started(challenge.id)
    except ProgressError as exc:
        typer.echo(f"Workspace created, but progress could not be saved. {exc}", err=True)
        raise typer.Exit(6) from exc
    typer.echo("Open the workspace in your editor and read README.md.")


def reset_workspace(
    challenge_id: str,
    yes: Annotated[bool, typer.Option("--yes", help="Confirm removal without prompting.")] = False,
) -> None:
    """Remove only the selected workspace after confirmation."""
    try:
        challenge = find_challenge(load_catalog(), challenge_id)
        manager = WorkspaceManager()
        path = manager.workspace_path(challenge.id)
        typer.echo(f"Workspace to remove: {path}")
        if not path.exists():
            raise WorkspaceError(f"No workspace exists for {challenge.id}.")
        if not yes and not typer.confirm("Remove this workspace and its changes?"):
            typer.echo("Reset cancelled.")
            return
        if manager.has_workspace(challenge.id):
            ProgressRepository(manager.data_dir).mark_started(challenge.id)
        manager.reset(challenge.id)
    except CatalogError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    except WorkspaceError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(5) from exc
    except ProgressError as exc:
        typer.echo(f"Workspace preserved because progress could not be saved. {exc}", err=True)
        raise typer.Exit(6) from exc
    typer.echo(f"Removed workspace for {challenge.id}.")
