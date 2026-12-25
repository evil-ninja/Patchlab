"""Exercise the real CLI and bundled suites through Docker only."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from patchlab.cli import app
from patchlab.core.catalog import bundled_challenge_directory
from patchlab.core.workspace import WorkspaceManager
from patchlab.runners import docker
from patchlab.storage.progress import ProgressRepository

pytestmark = pytest.mark.docker

_REFERENCES = {
    "PY-001": "calculator.py",
    "PY-002": "orders.py",
    "PY-003": "inventory.py",
    "PY-004": "test_shipping.py",
    "PY-005": "price_cache.py",
}


def test_all_bundled_checks_on_local_docker(
    tmp_path: Path, monkeypatch, docker_available: None
) -> None:
    data_dir = tmp_path / "data"
    monkeypatch.setattr("patchlab.core.workspace.user_data_path", lambda *a, **kw: data_dir)
    workspaces = WorkspaceManager(data_dir)
    runner = docker.DockerRunner(workspaces, tmp_path / "cache")
    monkeypatch.setattr("patchlab.commands.environment.DockerRunner", lambda *args: runner)
    monkeypatch.setattr("patchlab.commands.evaluation.DockerRunner", lambda _: runner)
    cli = CliRunner()
    assert cli.invoke(app, ["doctor"]).exit_code == 3
    setup = cli.invoke(app, ["setup"])
    assert setup.exit_code == 0, setup.output
    assert cli.invoke(app, ["setup"]).exit_code == 0
    doctor = cli.invoke(app, ["doctor"])
    assert doctor.exit_code == 0, doctor.output

    for challenge_id, filename in _REFERENCES.items():
        started = cli.invoke(app, ["start", challenge_id])
        assert started.exit_code == 0, started.output
        workspace = workspaces.workspace_path(challenge_id)
        if challenge_id == "PY-001":
            (workspace / "tests").mkdir()
            (workspace / "tests" / "test_fake.py").write_text(
                "def test_fake():\n    assert True\n", encoding="utf-8"
            )
        failed = cli.invoke(app, ["check", challenge_id])
        assert failed.exit_code == 1, (challenge_id, failed.output, failed.exception)
        assert "Incomplete" in failed.output
        record = ProgressRepository(data_dir).read_all()[challenge_id]
        assert record.status == "in_progress" and record.attempts == 1

        expected_attempts = 2
        if challenge_id == "PY-001":
            (workspace / filename).write_text("def broken syntax\n", encoding="utf-8")
            invalid = cli.invoke(app, ["check", challenge_id])
            assert invalid.exit_code == 1, invalid.output
            expected_attempts += 1

        reference = bundled_challenge_directory(challenge_id).joinpath("reference", filename)
        (workspace / filename).write_bytes(reference.read_bytes())
        passed = cli.invoke(app, ["check", challenge_id])
        assert passed.exit_code == 0, (challenge_id, passed.output, passed.exception)
        assert "Completed" in passed.output
        record = ProgressRepository(data_dir).read_all()[challenge_id]
        assert record.status == "completed" and record.attempts == expected_attempts

    other = workspaces.workspace_path("PY-002")
    reset = cli.invoke(app, ["reset", "PY-001", "--yes"])
    assert reset.exit_code == 0, reset.output
    assert not workspaces.workspace_path("PY-001").exists() and other.exists()
    assert ProgressRepository(data_dir).read_all()["PY-001"].status == "completed"
