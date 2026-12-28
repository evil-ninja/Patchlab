"""Exercise workspace confinement with temporary directories only."""

import os
import subprocess
from pathlib import Path

import pytest

from patchlab.core.workspace import WorkspaceError, WorkspaceManager


@pytest.fixture
def source(tmp_path: Path) -> Path:
    directory = tmp_path / "source"
    (directory / "starter" / "nested").mkdir(parents=True)
    (directory / "starter" / "nested" / "example.txt").write_text("starter", encoding="utf-8")
    (directory / "README.md").write_text("instructions", encoding="utf-8")
    (directory / "tests").mkdir()
    (directory / "tests" / "trusted.txt").write_text("trusted", encoding="utf-8")
    (directory / "reference").mkdir()
    (directory / "reference" / "answer.txt").write_text("answer", encoding="utf-8")
    return directory


def directory_link(link: Path, target: Path) -> None:
    """Create a directory link, using a junction on restricted Windows hosts."""
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            pytest.fail(f"Cannot create a test junction: {result.stderr or result.stdout}")


def test_copy_preserves_original_and_excludes_trusted_files(tmp_path: Path, source: Path) -> None:
    cache = source / "starter" / "nested" / "__pycache__"
    cache.mkdir()
    (cache / "example.pyc").write_bytes(b"generated")
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", source)
    assert (workspace / "README.md").read_text(encoding="utf-8") == "instructions"
    assert not (workspace / "tests").exists()
    assert not (workspace / "reference").exists()
    assert not (workspace / "nested" / "__pycache__").exists()
    (workspace / "nested" / "example.txt").write_text("edited", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="already exists"):
        manager.create("PY-001", source)
    assert (workspace / "nested" / "example.txt").read_text(encoding="utf-8") == "edited"
    assert (source / "starter" / "nested" / "example.txt").read_text(encoding="utf-8") == "starter"


def test_reset_removes_only_selected_workspace(tmp_path: Path, source: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    first = manager.create("PY-001", source)
    second = manager.create("PY-002", source)
    assert manager.reset("PY-001") == first
    assert not first.exists()
    assert (second / "README.md").is_file()
    assert source.is_dir()
    with pytest.raises(WorkspaceError, match="No workspace"):
        manager.reset("PY-001")


def test_reset_refuses_an_unowned_directory(tmp_path: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.root / "PY-001"
    workspace.mkdir(parents=True)
    sentinel = workspace / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="ownership marker"):
        manager.reset("PY-001")
    assert sentinel.read_text(encoding="utf-8") == "keep"


def test_reset_refuses_an_invalid_marker(tmp_path: Path, source: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", source)
    (workspace / ".patchlab-workspace").write_text("invalid", encoding="utf-8")
    with pytest.raises(WorkspaceError, match="ownership marker"):
        manager.reset("PY-001")
    assert workspace.is_dir()


@pytest.mark.parametrize(
    "challenge_id", ["../PY-001", "../../outside", "/tmp", "C:\\outside", "py-001"]
)
def test_invalid_ids_cannot_address_paths(tmp_path: Path, challenge_id: str) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    with pytest.raises(WorkspaceError, match="Invalid challenge ID"):
        manager.workspace_path(challenge_id)
    with pytest.raises(WorkspaceError, match="Invalid challenge ID"):
        manager.reset(challenge_id)


def test_linked_workspace_root_is_rejected(tmp_path: Path, source: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    manager.data_dir.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    directory_link(manager.root, outside)
    with pytest.raises(WorkspaceError, match="symbolic link or junction"):
        manager.create("PY-001", source)
    assert not (outside / "PY-001").exists()


def test_linked_target_is_rejected(tmp_path: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    manager.root.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    directory_link(manager.root / "PY-001", outside)
    with pytest.raises(WorkspaceError, match="symbolic link or junction"):
        manager.reset("PY-001")
    assert sentinel.read_text(encoding="utf-8") == "keep"


def test_link_inside_workspace_is_rejected(tmp_path: Path, source: Path) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", source)
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    directory_link(workspace / "linked", outside)
    with pytest.raises(WorkspaceError, match="symbolic link or junction"):
        manager.reset("PY-001")
    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert workspace.exists()


def test_linked_starter_is_rejected(tmp_path: Path, source: Path) -> None:
    linked_source = tmp_path / "linked-source"
    linked_source.mkdir()
    (linked_source / "README.md").write_text("instructions", encoding="utf-8")
    directory_link(linked_source / "starter", source / "starter")
    with pytest.raises(WorkspaceError, match="symbolic link or junction|must not contain links"):
        WorkspaceManager(tmp_path / "data").create("PY-001", linked_source)


def test_unavailable_storage_is_reported(tmp_path: Path, source: Path) -> None:
    data_file = tmp_path / "not-a-directory"
    data_file.write_text("keep", encoding="utf-8")
    with pytest.raises(WorkspaceError):
        WorkspaceManager(data_file).create("PY-001", source)
    assert data_file.read_text(encoding="utf-8") == "keep"


def test_execution_rejects_nested_mounts(tmp_path: Path, source: Path, monkeypatch) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", source)
    nested = workspace / "nested"
    monkeypatch.setattr("patchlab.core.workspace.os.path.ismount", lambda path: path == nested)
    with pytest.raises(WorkspaceError, match="nested mount"):
        manager.validate_for_execution("PY-001")


@pytest.mark.parametrize("directory", [".", "nested"])
def test_reset_preserves_mounted_directories(
    tmp_path: Path, source: Path, monkeypatch: pytest.MonkeyPatch, directory: str
) -> None:
    manager = WorkspaceManager(tmp_path / "data")
    workspace = manager.create("PY-001", source)
    mounted = workspace / directory
    monkeypatch.setattr(os.path, "ismount", lambda path: path == mounted)
    with pytest.raises(WorkspaceError, match="mount"):
        manager.reset("PY-001")
    assert (workspace / "nested" / "example.txt").is_file()
