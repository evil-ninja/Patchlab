"""CLI handlers for browsing the bundled challenge catalog."""

from typing import Annotated

import typer

from patchlab.core.catalog import CatalogError, find_challenge, load_catalog
from patchlab.core.manifest import DIFFICULTIES
from patchlab.display.terminal import render_catalog, render_challenge


def list_challenges(
    difficulty: Annotated[str | None, typer.Option(help="Filter by difficulty.")] = None,
    tag: Annotated[str | None, typer.Option(help="Filter by tag.")] = None,
) -> None:
    """List bundled challenges."""
    if difficulty is not None and difficulty not in DIFFICULTIES:
        typer.echo("Difficulty must be beginner, intermediate or advanced.", err=True)
        raise typer.Exit(2)
    try:
        challenges = load_catalog()
    except CatalogError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    render_catalog(
        tuple(
            challenge
            for challenge in challenges
            if (difficulty is None or challenge.difficulty == difficulty)
            and (tag is None or tag in challenge.tags)
        )
    )


def show_challenge(challenge_id: str) -> None:
    """Show details for a bundled challenge."""
    try:
        challenge = find_challenge(load_catalog(), challenge_id)
    except CatalogError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    render_challenge(challenge)
