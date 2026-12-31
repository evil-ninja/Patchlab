"""Check resource coverage and the wheel inspection guard."""

import zipfile
from importlib.resources import files
from pathlib import Path

import pytest

from scripts.verify_packaging import inspect_wheel, required_resources, verify_diagnostics


def test_fresh_install_may_lack_docker_but_requires_writable_storage() -> None:
    output = (
        "OK  PatchLab  installed\nOK  Python  supported\nFAIL  Docker CLI  missing\n"
        "FAIL  Docker daemon  stopped\nFAIL  Runner image  unavailable\n"
        "OK  Application data  writable\n"
    )
    verify_diagnostics(output)
    with pytest.raises(RuntimeError, match="failed Application data"):
        verify_diagnostics(output.replace("OK  Application data", "FAIL  Application data"))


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
