"""Tests for the package foundation."""

from importlib.metadata import version

from patchlab import __version__


def test_package_has_version() -> None:
    assert __version__ == "0.1.0"


def test_package_version_matches_installed_metadata() -> None:
    assert version("patchlab") == __version__
