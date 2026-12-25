"""Check resource coverage and the wheel inspection guard."""

import zipfile
from importlib.resources import files
from pathlib import Path

import pytest

from scripts.verify_packaging import inspect_wheel, required_resources


def test_required_resources_are_available() -> None:
    package = files("patchlab")
    for name in required_resources():
        resource = package.joinpath(*name.split("/")[1:])
        assert resource.is_file(), name
        assert resource.read_bytes(), name


def test_wheel_inspection_rejects_missing_resources(tmp_path: Path) -> None:
    wheel = tmp_path / "incomplete.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("patchlab/__init__.py", "")
    with pytest.raises(ValueError, match="missing resources"):
        inspect_wheel(wheel)


def test_wheel_inspection_accepts_complete_resource_set(tmp_path: Path) -> None:
    wheel = tmp_path / "complete.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for name in required_resources():
            archive.writestr(name, "resource")
    inspect_wheel(wheel)
