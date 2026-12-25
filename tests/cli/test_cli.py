"""Smoke tests for the root CLI."""

from typer.testing import CliRunner

from patchlab.cli import app


def test_help_displays_root_application() -> None:
    result = CliRunner().invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "Practice software maintenance tasks with PatchLab." in result.output


def test_no_arguments_displays_help() -> None:
    result = CliRunner().invoke(app, [])

    assert "Practice software maintenance tasks with PatchLab." in result.output
    assert result.exit_code == 2
