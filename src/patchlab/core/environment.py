"""Read-only environment diagnostics for the local CLI."""

import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from patchlab import __version__
from patchlab.core.paths import is_link_or_reparse
from patchlab.core.workspace import WorkspaceManager
from patchlab.runners.docker import DockerError, DockerRunner


@dataclass(frozen=True)
class Diagnostic:
    """One prerequisite and its actionable result."""

    name: str
    ok: bool
    detail: str


def _writable_directory(path: Path) -> bool:
    """Probe the nearest existing parent without creating application data."""
    try:
        if is_link_or_reparse(path):
            return False
        existing = path
        while not existing.exists() and existing != existing.parent:
            existing = existing.parent
        if not existing.is_dir():
            return False
        with tempfile.TemporaryFile(dir=existing):
            return True
    except OSError:
        return False


def diagnose_environment(
    runner: DockerRunner, workspaces: WorkspaceManager
) -> tuple[Diagnostic, ...]:
    """Report prerequisites without installing software or building an image."""
    checks = [
        Diagnostic("PatchLab", True, __version__),
        Diagnostic(
            "Python",
            sys.version_info >= (3, 11),
            f"{sys.version.split()[0]} (requires 3.11 or later)",
        ),
    ]
    docker_available = shutil.which("docker") is not None
    checks.append(
        Diagnostic(
            "Docker CLI",
            docker_available,
            "Available" if docker_available else "Install Docker and add its CLI to PATH.",
        )
    )
    endpoint = None
    if docker_available:
        try:
            endpoint = runner.check_daemon()
        except (DockerError, OSError) as exc:
            checks.append(
                Diagnostic("Docker daemon", False, f"{exc} Check the server with docker version.")
            )
        else:
            checks.append(
                Diagnostic("Docker daemon", True, "Local Linux daemon and controls verified.")
            )
    else:
        checks.append(Diagnostic("Docker daemon", False, "Install and start Docker first."))
    if endpoint is None:
        checks.append(
            Diagnostic("Runner image", False, "Check Docker first, then run patchlab setup.")
        )
    else:
        try:
            runner.check_image(endpoint)
        except (DockerError, OSError) as exc:
            detail = str(exc)
            if "patchlab setup" not in detail:
                detail += " Run patchlab setup."
            checks.append(Diagnostic("Runner image", False, detail))
        else:
            checks.append(Diagnostic("Runner image", True, "Verified local image is ready."))
    writable = _writable_directory(workspaces.data_dir)
    checks.append(
        Diagnostic(
            "Application data",
            writable,
            str(workspaces.data_dir)
            if writable
            else "Choose a writable application data location.",
        )
    )
    return tuple(checks)
