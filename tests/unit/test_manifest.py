"""Tests for strict, bounded manifest validation."""

import pytest

from patchlab.core.manifest import (
    MAX_MANIFEST_BYTES,
    ManifestValidationError,
    read_manifest,
    validate_manifest,
)


@pytest.fixture
def manifest() -> dict[str, object]:
    return {
        "schema_version": 1,
        "id": "PY-001",
        "title": "Fix the calculator",
        "language": "python",
        "difficulty": "beginner",
        "description": "Repair an arithmetic defect.",
        "estimated_minutes": 20,
        "tags": ["debugging"],
        "runner": "python-pytest",
        "timeout_seconds": 10,
    }


def test_valid_manifest(manifest: dict[str, object]) -> None:
    challenge = validate_manifest(manifest)
    assert challenge.id == "PY-001"
    assert challenge.tags == ("debugging",)


def test_missing_and_unknown_fields_are_rejected(manifest: dict[str, object]) -> None:
    del manifest["title"]
    with pytest.raises(ManifestValidationError, match="Missing fields: title"):
        validate_manifest(manifest)
    manifest["title"] = "Title"
    manifest["command"] = "anything"
    with pytest.raises(ManifestValidationError, match="Unknown fields: 'command'"):
        validate_manifest(manifest)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_version", 2),
        ("schema_version", True),
        ("id", "../bad"),
        ("id", "py-001"),
        ("title", 123),
        ("title", "bad\x1b[31m"),
        ("description", " "),
        ("description", "bad\rtext"),
        ("language", "javascript"),
        ("difficulty", "expert"),
        ("runner", "python-pytest; echo unsafe"),
        ("estimated_minutes", False),
        ("estimated_minutes", 481),
        ("timeout_seconds", 31),
        ("tags", "debugging"),
        ("tags", ["valid", 2]),
        ("tags", ["x" * 41]),
        ("tags", ["bad\x1b"]),
    ],
)
def test_invalid_fields_are_rejected(
    manifest: dict[str, object], field: str, value: object
) -> None:
    manifest[field] = value
    with pytest.raises(ManifestValidationError, match=field):
        validate_manifest(manifest)


@pytest.mark.parametrize(
    "content",
    [
        b"[broken",
        b"\xff",
        b"x" * (MAX_MANIFEST_BYTES + 1),
        b"x = " + b"[" * 1500 + b"]" * 1500,
        b"x = " + b"1" * 5000,
    ],
)
def test_malformed_or_oversized_files_are_rejected(tmp_path, content: bytes) -> None:
    path = tmp_path / "challenge.toml"
    path.write_bytes(content)
    with pytest.raises(ManifestValidationError):
        read_manifest(path)


def test_missing_file_is_reported(tmp_path) -> None:
    with pytest.raises(ManifestValidationError, match="Cannot read"):
        read_manifest(tmp_path / "missing.toml")
