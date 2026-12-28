"""Create and reset isolated learner workspaces without following links."""

import os
import shutil
import stat
from importlib.resources.abc import Traversable
from pathlib import Path

from platformdirs import user_data_path

from patchlab.core.manifest import is_challenge_id
from patchlab.core.paths import is_link_or_reparse

_MARKER = ".patchlab-workspace"


class WorkspaceError(ValueError):
    """A workspace operation failed or its target could not be proven safe."""


def _validate_reset_tree(root: Path) -> None:
    pending = [root]
    while pending:
        current = pending.pop()
        if is_link_or_reparse(current):
            raise WorkspaceError("Workspace contains a symbolic link or junction; reset refused.")
        if os.path.ismount(current):
            raise WorkspaceError("Workspace contains a mount; reset refused.")
        for child in current.iterdir():
            if is_link_or_reparse(child):
                raise WorkspaceError(
                    "Workspace contains a symbolic link or junction; reset refused."
                )
            if child.is_dir():
                pending.append(child)


def _copy_resource(source: Traversable, destination: Path) -> None:
    if isinstance(source, Path) and is_link_or_reparse(source):
        raise WorkspaceError("Bundled starter resources must not contain links.")
    if source.is_dir():
        destination.mkdir()
        for child in source.iterdir():
            if _is_generated_bytecode(child.name):
                continue
            if child.name in (".", "..") or "/" in child.name or "\\" in child.name:
                raise WorkspaceError("Invalid bundled starter file name.")
            _copy_resource(child, destination / child.name)
    elif source.is_file():
        with source.open("rb") as source_file, destination.open("xb") as destination_file:
            shutil.copyfileobj(source_file, destination_file)
    else:
        raise WorkspaceError("A bundled starter resource is missing or unsupported.")


def _is_generated_bytecode(name: str) -> bool:
    return name == "__pycache__" or name.endswith((".pyc", ".pyo"))


def _marker_content(challenge_id: str) -> bytes:
    return f"patchlab-workspace-v1\n{challenge_id}\n".encode("ascii")


class WorkspaceManager:
    """Manage challenge directories beneath the application data directory."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = (
            data_dir if data_dir is not None else user_data_path("PatchLab", appauthor=False)
        )
        self.root = self.data_dir / "workspaces"

    def workspace_path(self, challenge_id: str) -> Path:
        """Return a validated path without creating or removing anything."""
        if not is_challenge_id(challenge_id):
            raise WorkspaceError("Invalid challenge ID for a workspace.")
        try:
            target = self.root / challenge_id
            if any(is_link_or_reparse(path) for path in (self.data_dir, self.root, target)):
                raise WorkspaceError("Workspace path contains a symbolic link or junction.")
            if self.root.resolve().parent != self.data_dir.resolve():
                raise WorkspaceError("Workspace root is outside the application data directory.")
            if target.resolve().parent != self.root.resolve():
                raise WorkspaceError("Workspace path is outside the workspace root.")
            return target
        except OSError as exc:
            raise WorkspaceError(f"Cannot validate workspace path: {exc}") from exc

    def create(self, challenge_id: str, directory: Traversable) -> Path:
        """Copy starter files and instructions into a new workspace exclusively."""
        target = self.workspace_path(challenge_id)
        starter = directory.joinpath("starter")
        instructions = directory.joinpath("README.md")
        try:
            if any(
                isinstance(resource, Path) and is_link_or_reparse(resource)
                for resource in (starter, instructions)
            ):
                raise WorkspaceError("Bundled starter resources must not contain links.")
            if not starter.is_dir() or not instructions.is_file():
                raise WorkspaceError("Bundled starter files or learner instructions are missing.")
            if any(child.name.casefold() in ("readme.md", _MARKER) for child in starter.iterdir()):
                raise WorkspaceError("Bundled starter contains a reserved workspace file.")
            self.root.mkdir(parents=True, exist_ok=True)
            self.workspace_path(challenge_id)
            target.mkdir()
        except FileExistsError as exc:
            raise WorkspaceError(
                f"Workspace already exists at {target}. Continue editing it or use reset."
            ) from exc
        except OSError as exc:
            raise WorkspaceError(f"Cannot create workspace at {target}: {exc}") from exc
        try:
            with (target / _MARKER).open("xb") as marker:
                marker.write(_marker_content(challenge_id))
            for child in starter.iterdir():
                if _is_generated_bytecode(child.name):
                    continue
                if child.name in (".", "..") or "/" in child.name or "\\" in child.name:
                    raise WorkspaceError("Invalid bundled starter file name.")
                _copy_resource(child, target / child.name)
            _copy_resource(instructions, target / "README.md")
        except (OSError, WorkspaceError) as exc:
            raise WorkspaceError(
                f"Workspace creation failed at {target}; it may be incomplete. "
                f"Inspect it before using reset. {exc}"
            ) from exc
        return target

    def has_workspace(self, challenge_id: str) -> bool:
        """Check for an owned workspace without traversing learner files."""
        target = self.workspace_path(challenge_id)
        try:
            if not target.exists():
                return False
            marker = target / _MARKER
            if not target.is_dir() or is_link_or_reparse(marker) or not marker.is_file():
                raise WorkspaceError("Workspace ownership marker is missing or unsafe.")
            with marker.open("rb") as marker_file:
                if marker_file.read(128) != _marker_content(challenge_id):
                    raise WorkspaceError("Workspace ownership marker is invalid.")
            return True
        except OSError as exc:
            raise WorkspaceError(f"Cannot inspect workspace at {target}: {exc}") from exc

    def validate_for_execution(self, challenge_id: str) -> Path:
        """Reject links and special files before exposing a workspace to a runner."""
        target = self.workspace_path(challenge_id)
        if not self.has_workspace(challenge_id):
            raise WorkspaceError(f"No workspace exists for {challenge_id}.")
        pending = [target]
        try:
            while pending:
                directory = pending.pop()
                if is_link_or_reparse(directory):
                    raise WorkspaceError("Workspace contains a link or junction.")
                for child in directory.iterdir():
                    if is_link_or_reparse(child):
                        raise WorkspaceError("Workspace contains a link or junction.")
                    info = child.lstat()
                    if stat.S_ISDIR(info.st_mode):
                        if os.path.ismount(child):
                            raise WorkspaceError("Workspace contains a nested mount.")
                        pending.append(child)
                    elif not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                        raise WorkspaceError("Workspace contains a special or linked file.")
        except OSError as exc:
            raise WorkspaceError(f"Cannot validate workspace for execution: {exc}") from exc
        return target

    def reset(self, challenge_id: str) -> Path:
        """Remove an existing validated workspace after caller confirmation."""
        target = self.workspace_path(challenge_id)
        try:
            if not target.is_dir():
                raise WorkspaceError(f"No workspace exists for {challenge_id}.")
            if not self.has_workspace(challenge_id):
                raise WorkspaceError(f"No workspace exists for {challenge_id}.")
            _validate_reset_tree(target)
            self.workspace_path(challenge_id)
            shutil.rmtree(target)
        except OSError as exc:
            raise WorkspaceError(f"Cannot reset workspace at {target}: {exc}") from exc
        return target
