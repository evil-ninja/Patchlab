"""Unit tests for Docker image preparation and runner outcomes."""

import json
from pathlib import Path

import pytest

from patchlab.core.catalog import bundled_challenge_directory, load_catalog
from patchlab.core.workspace import WorkspaceManager
from patchlab.runners import docker
from patchlab.runners.base import RunnerStatus
from patchlab.runners.process import ProcessResult

IMAGE_ID = "sha256:" + "a" * 64
ENDPOINT = "npipe:////./pipe/dockerDesktopLinuxEngine"


def test_build_context_normalizes_only_line_endings(tmp_path: Path, monkeypatch) -> None:
    directory = tmp_path / "data" / "runner" / "python"
    directory.mkdir(parents=True)
    monkeypatch.setattr(docker, "files", lambda _: tmp_path)
    for name in docker._CONTEXT_FILES:
        (directory / name).write_bytes(b"first\nsecond\n")
    expected = docker._context()
    for name in docker._CONTEXT_FILES:
        (directory / name).write_bytes(b"first\r\nsecond\r\n")
    assert docker._context() == expected
    (directory / "requirements.txt").write_bytes(b"changed\r\n")
    assert docker._context()[1] != expected[1]


def test_setup_reuses_verified_image(monkeypatch) -> None:
    runner = docker.DockerRunner()
    monkeypatch.setattr(runner, "check_daemon", lambda: ENDPOINT)
    monkeypatch.setattr(runner, "check_image", lambda _: IMAGE_ID)

    def unexpected_build():
        raise AssertionError("A verified image should be reused")

    monkeypatch.setattr(runner, "prepare_image", unexpected_build)
    assert runner.ensure_image() == IMAGE_ID


def test_setup_builds_when_image_is_missing(monkeypatch) -> None:
    runner = docker.DockerRunner()
    monkeypatch.setattr(runner, "check_daemon", lambda: ENDPOINT)

    def missing_image(_):
        raise docker.DockerUnavailableError("Image missing")

    monkeypatch.setattr(runner, "check_image", missing_image)
    monkeypatch.setattr(runner, "prepare_image", lambda: IMAGE_ID)
    assert runner.ensure_image() == IMAGE_ID


def response(value, code: int = 0) -> ProcessResult:
    return ProcessResult(code, json.dumps(value).encode(), b"")


def test_run_arguments_are_fixed_and_restrictive(tmp_path: Path) -> None:
    arguments = docker._run_arguments(
        tmp_path / "workspace", tmp_path / "tests", IMAGE_ID, "patchlab-" + "b" * 32
    )
    assert arguments[0] == "run"
    for flag in (
        "--rm",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges:true",
        "--user=65532:65532",
        "--memory=256m",
        "--memory-swap=256m",
        "--cpus=1",
        "--pids-limit=64",
        "--ipc=none",
        "--log-driver=none",
    ):
        assert flag in arguments
    mounts = [arguments[i + 1] for i, arg in enumerate(arguments) if arg == "--mount"]
    assert len(mounts) == 2
    assert all(",readonly,bind-recursive=disabled" in mount for mount in mounts)
    assert "target=/workspace" in mounts[0]
    assert "target=/opt/patchlab/tests" in mounts[1]
    assert arguments[-4:] == [IMAGE_ID, "-I", "-B", "/opt/patchlab/runner_entry.py"]
    assert not any("privileged" in arg or "docker.sock" in arg for arg in arguments)


@pytest.mark.parametrize("value", ["latest", "sha256:bad", "--privileged"])
def test_invalid_image_ids_are_rejected(tmp_path: Path, value: str) -> None:
    with pytest.raises(docker.DockerError):
        docker._run_arguments(tmp_path, tmp_path, value, "patchlab-" + "a" * 32)


def test_mount_injection_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(docker.DockerError, match="mount paths"):
        docker._mount(tmp_path / "bad,source=other", "/workspace")


@pytest.mark.parametrize(
    "endpoint", ["ssh://host", "tcp://127.0.0.1:2375", "npipe:////server/pipe/docker"]
)
def test_remote_endpoints_are_rejected(monkeypatch, endpoint: str) -> None:
    monkeypatch.delenv("DOCKER_HOST", raising=False)
    monkeypatch.delenv("DOCKER_CONTEXT", raising=False)
    monkeypatch.setattr(docker, "_invoke", lambda *args, **kwargs: response(endpoint))
    with pytest.raises(docker.DockerUnavailableError, match="local Docker"):
        docker._local_endpoint()


def test_daemon_must_enforce_security_controls(monkeypatch) -> None:
    info = {
        "os": "linux",
        "kernel": "microsoft-standard-WSL2",
        "security": ["name=seccomp,profile=builtin"],
        "memory": True,
        "swap": True,
        "cpu": True,
        "pids": True,
    }
    monkeypatch.setattr(docker, "_local_endpoint", lambda: ENDPOINT)
    monkeypatch.setattr(docker, "_invoke", lambda *args, **kwargs: response(info))
    assert docker._check_daemon() == ENDPOINT
    info["security"] = ["name=seccomp,profile=unconfined"]
    with pytest.raises(docker.DockerUnavailableError, match="seccomp"):
        docker._check_daemon()
    info["security"] = ["name=seccomp,profile=default-custom"]
    with pytest.raises(docker.DockerUnavailableError, match="seccomp"):
        docker._check_daemon()
    info["security"] = ["name=seccomp,profile=builtin"]
    info["pids"] = False
    with pytest.raises(docker.DockerUnavailableError, match="resource limits"):
        docker._check_daemon()


def test_prepare_and_verify_image_identity(tmp_path: Path, monkeypatch) -> None:
    runner = docker.DockerRunner(cache_dir=tmp_path / "cache")
    _, fingerprint = docker._context()
    monkeypatch.setattr(docker, "_check_daemon", lambda: ENDPOINT)

    def invoke(arguments, *, endpoint, timeout=15):
        assert endpoint == ENDPOINT
        if arguments[:2] == ["image", "inspect"]:
            if arguments[-1] == docker._IMAGE_TAG:
                return ProcessResult(1, b"", b"No such image")
            return response({"id": IMAGE_ID, "labels": {docker._CONTEXT_LABEL: fingerprint}})
        assert arguments[0] == "build"
        Path(arguments[arguments.index("--iidfile") + 1]).write_text(IMAGE_ID, encoding="ascii")
        context = Path(arguments[-1])
        assert {p.name for p in context.iterdir()} == set(docker._CONTEXT_FILES)
        return ProcessResult(0, IMAGE_ID.encode(), b"")

    monkeypatch.setattr(docker, "_invoke", invoke)
    assert runner.prepare_image() == IMAGE_ID
    assert runner._ready_image(ENDPOINT) == IMAGE_ID
    monkeypatch.setattr(docker, "_context", lambda: ({}, "b" * 64))
    with pytest.raises(docker.DockerUnavailableError, match="outdated"):
        runner._ready_image(ENDPOINT)
    monkeypatch.setattr(docker, "_context", lambda: ({}, fingerprint))
    monkeypatch.setattr(docker, "_inspect_image", lambda *args: (IMAGE_ID, {}))
    with pytest.raises(docker.DockerUnavailableError, match="missing"):
        runner._ready_image(ENDPOINT)


def test_prepare_does_not_overwrite_unrecognized_metadata(tmp_path: Path, monkeypatch) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    metadata = cache / "runner-image.json"
    metadata.write_text("unrelated data", encoding="utf-8")
    monkeypatch.setattr(docker, "_check_daemon", lambda: ENDPOINT)
    with pytest.raises(docker.DockerError, match="Unrecognized runner metadata"):
        docker.DockerRunner(cache_dir=cache).prepare_image()
    assert metadata.read_text(encoding="utf-8") == "unrelated data"


@pytest.mark.parametrize(
    ("process", "status"),
    [
        (ProcessResult(0, b"ok\x1b", b""), RunnerStatus.PASSED),
        (ProcessResult(1, b"failure", b""), RunnerStatus.FAILED),
        (ProcessResult(-1, b"", b"", timed_out=True), RunnerStatus.TIMED_OUT),
        (ProcessResult(-1, b"", b"", output_limited=True), RunnerStatus.OUTPUT_LIMIT),
        (ProcessResult(125, b"", b"docker error"), RunnerStatus.ERROR),
    ],
)
def test_run_classifies_and_cleans_up(tmp_path: Path, monkeypatch, process, status) -> None:
    workspaces = WorkspaceManager(tmp_path / "data")
    workspaces.create("PY-001", bundled_challenge_directory("PY-001"))
    source = tmp_path / "bundle"
    (source / "tests").mkdir(parents=True)
    (source / "tests" / "test_example.py").write_text(
        "def test_example(): pass\n", encoding="utf-8"
    )
    monkeypatch.setattr(docker, "bundled_challenge_directory", lambda _: source)
    monkeypatch.setattr(docker, "_check_daemon", lambda: ENDPOINT)
    monkeypatch.setattr(docker.DockerRunner, "_ready_image", lambda self, endpoint: IMAGE_ID)
    calls = []

    def invoke(arguments, *, endpoint, timeout=15):
        calls.append(arguments)
        if arguments[0] == "run":
            assert timeout == 10
            return process
        return ProcessResult(1, b"", b"No such container")

    monkeypatch.setattr(docker, "_invoke", invoke)
    result = docker.DockerRunner(workspaces, tmp_path / "cache").run(load_catalog()[0])
    assert result.status == status
    assert "\x1b" not in result.stdout
    assert calls[1] == ["rm", "--force", calls[0][calls[0].index("--name") + 1]]
