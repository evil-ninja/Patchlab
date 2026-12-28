"""Tests for bounded and progressively selected hints."""

from pathlib import Path

import pytest

from patchlab.core.catalog import bundled_challenge_directory, load_catalog
from patchlab.core.hints import HintError, read_hint


def test_all_bundled_hints_are_available_and_distinct() -> None:
    for challenge in load_catalog():
        directory = bundled_challenge_directory(challenge.id)
        hints = [read_hint(directory, level) for level in range(1, 4)]
        assert len(set(hints)) == 3


@pytest.mark.parametrize("level", [0, 4, True, "1"])
def test_invalid_levels_are_rejected(tmp_path: Path, level) -> None:
    with pytest.raises(HintError, match="level must"):
        read_hint(tmp_path, level)


@pytest.mark.parametrize("content", [b"", b"\xff", b"bad\x1b", b"x" * 16_385])
def test_invalid_hint_files_are_rejected(tmp_path: Path, content: bytes) -> None:
    hints = tmp_path / "hints"
    hints.mkdir()
    (hints / "01.md").write_bytes(content)
    with pytest.raises(HintError):
        read_hint(tmp_path, 1)


def test_multiline_windows_hint(tmp_path: Path) -> None:
    hints = tmp_path / "hints"
    hints.mkdir()
    (hints / "01.md").write_bytes(b"First\r\nSecond\r\n")
    assert read_hint(tmp_path, 1) == "First\nSecond"


def test_missing_hint_is_reported(tmp_path: Path) -> None:
    with pytest.raises(HintError, match="unavailable"):
        read_hint(tmp_path, 1)
