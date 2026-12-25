"""Run harmless synthetic fixtures only inside Docker containers."""

from dataclasses import replace
from pathlib import Path

import pytest

from patchlab.core.catalog import load_catalog
from patchlab.core.workspace import WorkspaceManager
from patchlab.runners import docker
from patchlab.runners.base import RunnerStatus

pytestmark = pytest.mark.docker


def test_restricted_runner_on_local_docker(
    tmp_path: Path, monkeypatch, docker_available: None
) -> None:
    endpoint = docker._local_endpoint()

    bundle = tmp_path / "bundle"
    (bundle / "starter").mkdir(parents=True)
    (bundle / "tests").mkdir()
    (bundle / "README.md").write_text("Synthetic runner fixture.", encoding="utf-8")
    (bundle / "starter" / "answer.py").write_text("value = 42\n", encoding="utf-8")
    trusted = bundle / "tests" / "test_restricted.py"
    trusted.write_text(
        """import os
from pathlib import Path
import pytest
from answer import value

def test_restrictions():
    assert value == 42
    assert os.getuid() == 65532
    assert os.statvfs("/").f_flag & os.ST_RDONLY
    assert set(os.listdir("/sys/class/net")) == {"lo"}
    assert "NoNewPrivs:\\t1" in Path("/proc/self/status").read_text()
    for path in (Path("/workspace/answer.py"), Path(__file__)):
        with pytest.raises(OSError):
            with path.open("a") as file:
                file.write("unexpected")
""",
        encoding="utf-8",
    )
    sentinel = tmp_path / "host-only-sentinel.txt"
    sentinel.write_text("private fixture", encoding="utf-8")
    (bundle / "tests" / "test_host_sentinel.py").write_text(
        f"from pathlib import Path\n\ndef test_host_sentinel_is_not_mounted():\n"
        f"    assert not Path({str(sentinel)!r}).exists()\n",
        encoding="utf-8",
    )
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", bundle)
    monkeypatch.setattr(docker, "bundled_challenge_directory", lambda _: bundle)
    names = []
    original_arguments = docker._run_arguments

    def record_name(workspace, tests, image_id, name):
        names.append(name)
        return original_arguments(workspace, tests, image_id, name)

    monkeypatch.setattr(docker, "_run_arguments", record_name)
    runner = docker.DockerRunner(manager, tmp_path / "cache")
    image = runner.prepare_image()
    assert runner._ready_image(endpoint) == image
    challenge = load_catalog()[0]
    result = runner.run(challenge)
    assert result.status == RunnerStatus.PASSED, (result.message, result.stdout, result.stderr)
    assert sentinel.read_text(encoding="utf-8") == "private fixture"

    (workspace / "answer.py").write_text("value = 0\n", encoding="utf-8")
    result = runner.run(challenge)
    assert result.status == RunnerStatus.FAILED, (result.message, result.stdout, result.stderr)

    trusted.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    monkeypatch.setattr(docker, "load_catalog", lambda: (replace(challenge, timeout_seconds=1),))
    result = runner.run(challenge)
    assert result.status == RunnerStatus.TIMED_OUT, (result.message, result.stderr)
    for name in names:
        inspection = docker._invoke(["container", "inspect", name], endpoint=endpoint)
        assert inspection.returncode != 0 and b"No such" in inspection.stderr
