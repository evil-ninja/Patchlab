"""Test doctor and setup error reporting."""

from typer.testing import CliRunner

from patchlab.cli import app
from patchlab.core.environment import Diagnostic
from patchlab.runners.docker import DockerUnavailableError


def test_doctor_reports_missing_prerequisites(monkeypatch) -> None:
    monkeypatch.setattr(
        "patchlab.commands.environment.diagnose_environment",
        lambda *args: (Diagnostic("Docker CLI", False, "Install Docker."),),
    )
    result = CliRunner().invoke(app, ["doctor"])
    assert result.exit_code == 3 and "Install Docker." in result.output


def test_setup_reports_unavailable_runner(monkeypatch) -> None:
    class Unavailable:
        def ensure_image(self):
            raise DockerUnavailableError("Start Docker Desktop.")

    monkeypatch.setattr("patchlab.commands.environment.DockerRunner", Unavailable)
    result = CliRunner().invoke(app, ["setup"])
    assert result.exit_code == 3 and "Start Docker Desktop." in result.output
