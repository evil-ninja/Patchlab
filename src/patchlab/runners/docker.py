"""Docker adapter for the fixed, locally built Python runner."""

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import uuid
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

from platformdirs import user_cache_path

from patchlab.core.catalog import (
    CatalogError,
    bundled_challenge_directory,
    find_challenge,
    load_catalog,
)
from patchlab.core.manifest import Challenge
from patchlab.core.paths import is_link_or_reparse
from patchlab.core.workspace import WorkspaceError, WorkspaceManager
from patchlab.runners.base import RunnerResult, RunnerStatus
from patchlab.runners.process import ProcessResult, execute

_IMAGE_TAG = "patchlab-python-runner:0.1.0"
_CONTEXT_LABEL = "org.patchlab.runner.context"
_METADATA_FORMAT = "patchlab-python-runner-v1"
_CONTEXT_FILES = ("Dockerfile", "requirements.txt", "runner_entry.py")
_OUTPUT_LIMIT = 65_536
_IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")
_NAME = re.compile(r"patchlab-[0-9a-f]{32}")
_NPIPE = re.compile(r"npipe:////\./pipe/[A-Za-z0-9_.-]+")
_INFO_FORMAT = (
    '{"os":{{json .OSType}},"kernel":{{json .KernelVersion}},'
    '"security":{{json .SecurityOptions}},"memory":{{json .MemoryLimit}},'
    '"swap":{{json .SwapLimit}},"cpu":{{json .CPUCfsQuota}},"pids":{{json .PidsLimit}}}'
)
_IMAGE_FORMAT = '{"id":{{json .Id}},"labels":{{json .Config.Labels}}}'


class DockerError(ValueError):
    """The local runner could not be prepared or used safely."""


class DockerUnavailableError(DockerError):
    """Docker or the required local runner image is unavailable."""


def _environment() -> dict[str, str]:
    return {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(("DOCKER_", "BUILDKIT_", "BUILDX_"))
    }


def _invoke(arguments: list[str], *, endpoint: str | None, timeout: float = 15) -> ProcessResult:
    """Use an empty Docker config for daemon calls to prevent proxy injection."""
    try:
        if endpoint is None:
            return execute(
                ["docker", *arguments],
                timeout=timeout,
                output_limit=_OUTPUT_LIMIT,
                environment=_environment(),
            )
        with tempfile.TemporaryDirectory(prefix="patchlab-docker-config-") as config:
            return execute(
                ["docker", "--config", config, "--host", endpoint, *arguments],
                timeout=timeout,
                output_limit=_OUTPUT_LIMIT,
                environment=_environment(),
            )
    except (OSError, TimeoutError, subprocess.SubprocessError) as exc:
        raise DockerUnavailableError(
            "Cannot run the Docker CLI. Start Docker Desktop first."
        ) from exc


def _json_output(result: ProcessResult, description: str):
    if result.returncode or result.timed_out or result.output_limited:
        raise DockerUnavailableError(f"Cannot inspect {description} using Docker.")
    try:
        return json.loads(result.stdout)
    except (ValueError, UnicodeError) as exc:
        raise DockerUnavailableError(f"Docker returned invalid {description} metadata.") from exc


def _local_endpoint() -> str:
    if os.environ.get("DOCKER_HOST") or os.environ.get("DOCKER_CONTEXT"):
        raise DockerUnavailableError(
            "Unset DOCKER_HOST and DOCKER_CONTEXT to use the local context."
        )
    result = _invoke(
        ["context", "inspect", "--format", "{{json .Endpoints.docker.Host}}"], endpoint=None
    )
    endpoint = _json_output(result, "context")
    if not isinstance(endpoint, str):
        raise DockerUnavailableError("Docker context does not specify a local endpoint.")
    unix_path = endpoint.removeprefix("unix://")
    local_unix = (
        endpoint.startswith("unix:///")
        and ".." not in Path(unix_path).parts
        and not any(char in endpoint for char in "\r\n\x00")
    )
    if not _NPIPE.fullmatch(endpoint) and not local_unix:
        raise DockerUnavailableError("Only a local Docker named pipe or Unix socket is supported.")
    return endpoint


def _check_daemon() -> str:
    endpoint = _local_endpoint()
    info = _json_output(_invoke(["info", "--format", _INFO_FORMAT], endpoint=endpoint), "daemon")
    if not isinstance(info, dict) or info.get("os") != "linux":
        raise DockerUnavailableError("Docker must run Linux containers.")
    if sys.platform == "win32" and "wsl2" not in str(info.get("kernel", "")).lower():
        raise DockerUnavailableError("Docker Desktop must use its WSL 2 Linux backend.")
    security = info.get("security")
    if not isinstance(security, list) or not any(
        isinstance(option, str)
        and option in {"name=seccomp,profile=builtin", "name=seccomp,profile=default"}
        for option in security
    ):
        raise DockerUnavailableError("Docker must enable its default seccomp profile.")
    if not all(info.get(key) is True for key in ("memory", "swap", "cpu", "pids")):
        raise DockerUnavailableError("Docker does not report all required resource limits.")
    return endpoint


def _mount(source: Path, target: str) -> str:
    path = str(source.resolve())
    if any(char in path for char in ',"\r\n\x00'):
        raise DockerError("Docker mount paths cannot contain commas, quotes or control characters.")
    return f"type=bind,source={path},target={target},readonly,bind-recursive=disabled"


def _run_arguments(workspace: Path, tests: Path, image_id: str, name: str) -> list[str]:
    if not _IMAGE_ID.fullmatch(image_id) or not _NAME.fullmatch(name):
        raise DockerError("Invalid runner image ID or container name.")
    return [
        "run",
        "--rm",
        "--name",
        name,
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
        "--ulimit=core=0",
        "--ulimit=nofile=128:128",
        "--ulimit=fsize=8388608:8388608",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=32m,mode=1777",
        "--mount",
        _mount(workspace, "/workspace"),
        "--mount",
        _mount(tests, "/opt/patchlab/tests"),
        "--workdir=/tmp",
        "--env=HOME=/tmp",
        "--env=PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
        "--entrypoint=/usr/local/bin/python",
        image_id,
        "-I",
        "-B",
        "/opt/patchlab/runner_entry.py",
    ]


def _context() -> tuple[dict[str, bytes], str]:
    root = files("patchlab").joinpath("data", "runner", "python")
    # Hash exactly the bytes staged for Docker, including on older Windows checkouts.
    contents = {
        name: root.joinpath(name).read_bytes().replace(b"\r\n", b"\n") for name in _CONTEXT_FILES
    }
    digest = hashlib.sha256()
    for name, content in contents.items():
        digest.update(name.encode("ascii") + b"\0" + hashlib.sha256(content).digest())
    return contents, digest.hexdigest()


def _inspect_image(endpoint: str, reference: str) -> tuple[str, dict[str, str]] | None:
    result = _invoke(["image", "inspect", "--format", _IMAGE_FORMAT, reference], endpoint=endpoint)
    if result.returncode and b"No such image" in result.stderr and not result.timed_out:
        return None
    data = _json_output(result, "runner image")
    if not isinstance(data, dict) or not isinstance(data.get("id"), str):
        raise DockerError("Invalid runner image metadata.")
    image_id = data["id"]
    labels = data.get("labels") or {}
    if not _IMAGE_ID.fullmatch(image_id) or not isinstance(labels, dict):
        raise DockerError("Invalid runner image identity.")
    return image_id, labels


def _stage_tests(source: Traversable, destination: Path) -> int:
    """Copy only bundled test resources into a dedicated, readable mount directory."""
    if isinstance(source, Path) and is_link_or_reparse(source):
        raise DockerError("Bundled tests must not contain links.")
    if source.is_dir():
        destination.mkdir(mode=0o755)
        destination.chmod(0o755)
        count = 0
        for child in source.iterdir():
            if child.name == "__pycache__" or child.name.endswith((".pyc", ".pyo")):
                continue
            if child.name in (".", "..") or "/" in child.name or "\\" in child.name:
                raise DockerError("Invalid bundled test file name.")
            count += _stage_tests(child, destination / child.name)
        return count
    if not source.is_file():
        raise DockerError("Bundled trusted tests are missing.")
    with source.open("rb") as input_file, destination.open("xb") as output_file:
        content = input_file.read(1_048_577)
        if len(content) > 1_048_576:
            raise DockerError("A bundled test file exceeds the staging limit.")
        output_file.write(content)
    destination.chmod(0o644)
    return int(source.name.endswith(".py"))


def _safe_output(content: bytes) -> str:
    return "".join(
        char if char.isprintable() or char in "\n\t" else "\ufffd"
        for char in content.decode("utf-8", errors="replace")
    )


def _read_metadata(path: Path) -> dict:
    with path.open("rb") as source:
        content = source.read(4097)
    try:
        data = json.loads(content) if len(content) <= 4096 else None
    except ValueError as exc:
        raise DockerError(
            "Unrecognized runner metadata. Inspect the cache before rebuilding."
        ) from exc
    if not isinstance(data, dict) or data.get("format") != _METADATA_FORMAT:
        raise DockerError("Unrecognized runner metadata. Inspect the cache before rebuilding.")
    return data


class DockerRunner:
    """Run validated challenges using only the approved local image and mounts."""

    def __init__(self, workspaces: WorkspaceManager | None = None, cache_dir: Path | None = None):
        self.workspaces = workspaces if workspaces is not None else WorkspaceManager()
        self.cache_dir = (
            cache_dir
            if cache_dir is not None
            else user_cache_path("PatchLab", appauthor=False) / "runner"
        )

    def _metadata_path(self, *, create: bool = True) -> Path:
        if any(is_link_or_reparse(path) for path in (self.cache_dir.parent, self.cache_dir)):
            raise DockerError("Runner cache directory must not be a link or junction.")
        if create:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        path = self.cache_dir / "runner-image.json"
        if is_link_or_reparse(path):
            raise DockerError("Runner image metadata must not be a link.")
        if path.exists():
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                raise DockerError("Runner image metadata must be a private regular file.")
        return path

    def prepare_image(self) -> str:
        """Build the packaged context and record the verified local image ID."""
        try:
            endpoint = _check_daemon()
            contents, fingerprint = _context()
            metadata = self._metadata_path()
            if metadata.exists():
                _read_metadata(metadata)
            existing = _inspect_image(endpoint, _IMAGE_TAG)
            if existing is not None and existing[1].get(_CONTEXT_LABEL) != fingerprint:
                raise DockerError(
                    f"The runner tag {_IMAGE_TAG} belongs to a different build. "
                    "Check which PatchLab installation is active before retrying setup."
                )
            with tempfile.TemporaryDirectory(
                prefix="patchlab-build-", dir=self.cache_dir
            ) as temporary:
                root = Path(temporary)
                context = root / "context"
                context.mkdir()
                for name, content in contents.items():
                    (context / name).write_bytes(content)
                iidfile = root / "image.id"
                result = _invoke(
                    [
                        "build",
                        "--quiet",
                        "--pull=false",
                        "--tag",
                        _IMAGE_TAG,
                        "--iidfile",
                        str(iidfile),
                        "--label",
                        f"{_CONTEXT_LABEL}={fingerprint}",
                        str(context),
                    ],
                    endpoint=endpoint,
                    timeout=600,
                )
                if (
                    result.returncode
                    or result.timed_out
                    or result.output_limited
                    or not iidfile.is_file()
                ):
                    raise DockerError(
                        "Runner image build failed. Check Docker Desktop and network access."
                    )
                image_id = iidfile.read_text(encoding="ascii").strip()
                if not _IMAGE_ID.fullmatch(image_id):
                    raise DockerError("Docker did not produce a valid runner image ID.")
                inspected = _inspect_image(endpoint, image_id)
                if (
                    inspected is None
                    or inspected[0] != image_id
                    or inspected[1].get(_CONTEXT_LABEL) != fingerprint
                ):
                    raise DockerError("Built runner image identity could not be verified.")
            with tempfile.TemporaryDirectory(dir=self.cache_dir) as temporary:
                staged = Path(temporary) / "image.json"
                staged.write_text(
                    json.dumps(
                        {"format": _METADATA_FORMAT, "image_id": image_id, "context": fingerprint}
                    ),
                    encoding="utf-8",
                )
                os.replace(staged, metadata)
            return image_id
        except OSError as exc:
            raise DockerError(f"Cannot prepare the runner image: {exc}") from exc

    def _ready_image(self, endpoint: str) -> str:
        _, fingerprint = _context()
        path = self._metadata_path(create=False)
        if not path.is_file():
            raise DockerUnavailableError("Runner image is not prepared. Run patchlab setup first.")
        data = _read_metadata(path)
        if data.get("context") != fingerprint:
            raise DockerUnavailableError(
                "Runner image metadata is outdated. Check your active virtual environment."
            )
        image_id = data.get("image_id")
        if not isinstance(image_id, str) or not _IMAGE_ID.fullmatch(image_id):
            raise DockerUnavailableError("Runner image ID is invalid. Run setup again.")
        inspected = _inspect_image(endpoint, image_id)
        if (
            inspected is None
            or inspected[0] != image_id
            or inspected[1].get(_CONTEXT_LABEL) != fingerprint
        ):
            raise DockerUnavailableError("Verified runner image is missing. Run setup again.")
        return image_id

    @staticmethod
    def check_daemon() -> str:
        """Validate the local Docker daemon and required security controls."""
        return _check_daemon()

    def check_image(self, endpoint: str) -> str:
        """Return the verified image ID without building or changing the cache."""
        return self._ready_image(endpoint)

    def ensure_image(self) -> str:
        """Reuse a verified local image or prepare it when it is unavailable."""
        endpoint = self.check_daemon()
        try:
            return self.check_image(endpoint)
        except DockerUnavailableError:
            return self.prepare_image()

    def run(self, challenge: Challenge) -> RunnerResult:
        """Execute the catalog's trusted tests with a validated learner workspace."""
        try:
            approved = find_challenge(load_catalog(), challenge.id)
            if approved.runner != "python-pytest" or not 1 <= approved.timeout_seconds <= 30:
                raise DockerError("Unsupported runner or timeout.")
            workspace = self.workspaces.validate_for_execution(approved.id)
            source = bundled_challenge_directory(approved.id).joinpath("tests")
            if not source.is_dir():
                raise DockerError("Bundled trusted tests are not available for this challenge.")
            endpoint = _check_daemon()
            image_id = self._ready_image(endpoint)
            with tempfile.TemporaryDirectory(prefix="patchlab-tests-") as temporary:
                tests = Path(temporary) / "tests"
                if not _stage_tests(source, tests):
                    raise DockerError("Bundled trusted tests contain no Python test files.")
                name = f"patchlab-{uuid.uuid4().hex}"
                arguments = _run_arguments(workspace, tests, image_id, name)
                try:
                    result = _invoke(arguments, endpoint=endpoint, timeout=approved.timeout_seconds)
                finally:
                    active_error = sys.exception()
                    try:
                        cleanup = _invoke(["rm", "--force", name], endpoint=endpoint, timeout=10)
                    except DockerError:
                        cleanup = None
                        if active_error is not None:
                            active_error.add_note("Container cleanup could not be verified.")
                cleanup_failed = bool(
                    cleanup is None
                    or cleanup.timed_out
                    or cleanup.output_limited
                    or (cleanup.returncode and b"No such container" not in cleanup.stderr)
                )
                if cleanup_failed:
                    return RunnerResult(
                        RunnerStatus.ERROR, message="Container cleanup could not be verified."
                    )
            stdout, stderr = _safe_output(result.stdout), _safe_output(result.stderr)
            if result.timed_out:
                status, message = RunnerStatus.TIMED_OUT, "Execution exceeded the time limit."
            elif result.output_limited:
                status, message = RunnerStatus.OUTPUT_LIMIT, "Execution exceeded the output limit."
            elif result.returncode == 0:
                status, message = RunnerStatus.PASSED, ""
            elif result.returncode == 1:
                status, message = RunnerStatus.FAILED, ""
            else:
                status, message = RunnerStatus.ERROR, "Docker or the test runner failed."
            return RunnerResult(status, stdout, stderr, result.returncode, message)
        except DockerUnavailableError as exc:
            return RunnerResult(RunnerStatus.UNAVAILABLE, message=str(exc))
        except (DockerError, WorkspaceError, CatalogError, OSError) as exc:
            return RunnerResult(RunnerStatus.ERROR, message=str(exc))
