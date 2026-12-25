"""Reject unsafe mounts and cleanup failures before challenge execution."""

import os
from pathlib import Path

import pytest

from patchlab.core.catalog import bundled_challenge_directory, load_catalog
from patchlab.core.workspace import WorkspaceError, WorkspaceManager
from patchlab.runners import docker
from patchlab.runners.base import RunnerStatus
from patchlab.runners.process import ProcessResult


def test_workspace_hardlink_is_rejected(tmp_path: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", bundled_challenge_directory("PY-001"))
    sentinel = tmp_path / "outside.txt"
    sentinel.write_text("private", encoding="utf-8")
    os.link(sentinel, workspace / "linked.txt")
    with pytest.raises(WorkspaceError, match="linked file"):
        manager.validate_for_execution("PY-001")
    assert sentinel.read_text(encoding="utf-8") == "private"


def test_cleanup_failure_is_reported(tmp_path: Path, monkeypatch) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    manager.create("PY-001", bundled_challenge_directory("PY-001"))
    source = tmp_path / "bundle"
    (source / "tests").mkdir(parents=True)
    (source / "tests" / "test_example.py").write_text(
        "def test_example(): pass\n", encoding="utf-8"
    )
    monkeypatch.setattr(docker, "bundled_challenge_directory", lambda _: source)
    monkeypatch.setattr(docker, "_check_daemon", lambda: "unix:///var/run/docker.sock")
    monkeypatch.setattr(docker.DockerRunner, "_ready_image", lambda *args: "sha256:" + "a" * 64)
    monkeypatch.setattr(
        docker,
        "_invoke",
        lambda args, **kwargs: ProcessResult(0 if args[0] == "run" else 1, b"", b"error"),
    )
    result = docker.DockerRunner(manager, tmp_path / "cache").run(load_catalog()[0])
    assert result.status == RunnerStatus.ERROR
    assert "cleanup" in result.message
