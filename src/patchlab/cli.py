"""The root command-line application for PatchLab."""

import logging

import typer

from patchlab.commands.catalog import list_challenges, show_challenge
from patchlab.commands.environment import doctor, setup
from patchlab.commands.evaluation import check_challenge
from patchlab.commands.learning import show_hint, show_progress
from patchlab.commands.workspace import reset_workspace, start_workspace

app = typer.Typer(
    help="Practice software maintenance tasks with PatchLab.",
    no_args_is_help=True,
    add_completion=False,
)
app.command("list")(list_challenges)
app.command("show")(show_challenge)
app.command("start")(start_workspace)
app.command("reset")(reset_workspace)
app.command("hint")(show_hint)
app.command("progress")(show_progress)
app.command("check")(check_challenge)
app.command("doctor")(doctor)
app.command("setup")(setup)


@app.callback()
def root() -> None:
    """Provide a root command for the CLI."""


def main() -> None:
    """Run the PatchLab command-line application."""
    evaluation_log = logging.getLogger("patchlab.core.evaluator")
    if not evaluation_log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        evaluation_log.addHandler(handler)
    evaluation_log.setLevel(logging.INFO)
    evaluation_log.propagate = False
    app()
