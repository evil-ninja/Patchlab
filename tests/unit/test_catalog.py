"""Tests for catalog discovery, ordering and error handling."""

from pathlib import Path

import pytest

from patchlab.core.catalog import CatalogError, find_challenge, load_catalog


def write_manifest(root: Path, directory: str, challenge_id: str) -> None:
    folder = root / directory
    folder.mkdir()
    (folder / "challenge.toml").write_text(
        f'''schema_version = 1
id = "{challenge_id}"
title = "Example"
language = "python"
difficulty = "beginner"
description = "Example description"
estimated_minutes = 10
tags = ["testing"]
runner = "python-pytest"
timeout_seconds = 10
''',
        encoding="utf-8",
    )


def test_catalog_is_ordered_by_id(tmp_path: Path) -> None:
    write_manifest(tmp_path, "a", "PY-002")
    write_manifest(tmp_path, "z", "PY-001")
    catalog = load_catalog(tmp_path)
    assert [challenge.id for challenge in catalog] == ["PY-001", "PY-002"]
    assert find_challenge(catalog, "PY-002").title == "Example"


def test_duplicate_ids_are_rejected(tmp_path: Path) -> None:
    write_manifest(tmp_path, "a", "PY-001")
    write_manifest(tmp_path, "b", "PY-001")
    with pytest.raises(CatalogError, match="duplicate challenge ID PY-001"):
        load_catalog(tmp_path)


def test_missing_manifest_is_reported(tmp_path: Path) -> None:
    (tmp_path / "broken").mkdir()
    with pytest.raises(CatalogError, match="Catalog error in broken"):
        load_catalog(tmp_path)


def test_missing_catalog_is_reported(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match="Cannot read"):
        load_catalog(tmp_path / "missing")


@pytest.mark.parametrize("challenge_id", ["../PY-001", "/PY-001", "PY-999"])
def test_unknown_or_invalid_ids_are_rejected(challenge_id: str) -> None:
    with pytest.raises(CatalogError):
        find_challenge((), challenge_id)


def test_bundled_catalog_has_five_challenges() -> None:
    assert [challenge.id for challenge in load_catalog()] == [f"PY-{n:03}" for n in range(1, 6)]
