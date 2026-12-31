"""Test environment diagnostics without requiring Docker."""

from pathlib import Path

from patchlab.core.environment import _writable_directory, diagnose_environment
from patchlab.core.workspace import WorkspaceManager
from patchlab.runners.docker import DockerUnavailableError


class StubDocker:
    """Provide controlled daemon and image results."""

    def __init__(self, *, daemon: bool = True, image: bool = True) -> None:
        self.daemon = daemon
        self.image = image

    def check_daemon(self) -> str:
        if not self.daemon:
            raise DockerUnavailableError("Daemon stopped.")
        return "local"

    def check_image(self, endpoint: str) -> str:
        assert endpoint == "local"
        if not self.image:
            raise DockerUnavailableError("Image missing.")
        return "sha256:example"


def test_diagnostics_do_not_create_data_directory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("patchlab.core.environment.shutil.which", lambda _: "docker")
    workspaces = WorkspaceManager(tmp_path / "data")
    checks = diagnose_environment(StubDocker(), workspaces)
    assert all(check.ok for check in checks)
    assert not workspaces.data_dir.exists()


def test_missing_docker_and_image_are_reported(tmp_path: Path, monkeypatch) -> None:
    workspaces = WorkspaceManager(tmp_path / "data")
    monkeypatch.setattr("patchlab.core.environment.shutil.which", lambda _: None)
    checks = {check.name: check for check in diagnose_environment(StubDocker(), workspaces)}
    assert not checks["Docker CLI"].ok and not checks["Docker daemon"].ok
    assert not checks["Runner image"].ok
    monkeypatch.setattr("patchlab.core.environment.shutil.which", lambda _: "docker")
    checks = {
        check.name: check for check in diagnose_environment(StubDocker(image=False), workspaces)
    }
    assert checks["Docker daemon"].ok and not checks["Runner image"].ok
    assert checks["Runner image"].detail.count("patchlab setup") == 1
    checks = {
        check.name: check for check in diagnose_environment(StubDocker(daemon=False), workspaces)
    }
    assert not checks["Docker daemon"].ok and not checks["Runner image"].ok
    assert "docker version" in checks["Docker daemon"].detail


def test_unwritable_data_location_is_reported(tmp_path: Path) -> None:
    file = tmp_path / "file"
    file.write_text("not a directory", encoding="utf-8")
    assert not _writable_directory(file)
    assert not _writable_directory(file / "child")
