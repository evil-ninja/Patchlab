"""CLI handlers for environment diagnosis and runner preparation."""

import typer

from patchlab.core.environment import diagnose_environment
from patchlab.core.workspace import WorkspaceManager
from patchlab.display.terminal import render_diagnostics
from patchlab.runners.docker import DockerError, DockerRunner


def doctor() -> None:
    """Check local prerequisites without changing the Docker configuration."""
    workspaces = WorkspaceManager()
    checks = diagnose_environment(DockerRunner(workspaces), workspaces)
    render_diagnostics(checks)
    if not all(check.ok for check in checks):
        raise typer.Exit(3)


def setup() -> None:
    """Build and verify the packaged Python runner image."""
    try:
        image_id = DockerRunner().ensure_image()
    except (DockerError, OSError) as exc:
        typer.echo(f"Runner setup failed. {exc}", err=True)
        raise typer.Exit(3) from exc
    except Exception as exc:
        typer.echo("Unexpected runner setup error (SETUP-01).", err=True)
        raise typer.Exit(6) from exc
    typer.echo(f"Python runner is ready: {image_id}")
