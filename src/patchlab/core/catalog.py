"""Discover validated metadata from the bundled challenge catalog."""

from importlib.resources import files
from importlib.resources.abc import Traversable

from patchlab.core.manifest import (
    Challenge,
    ManifestValidationError,
    is_challenge_id,
    read_manifest,
)


class CatalogError(ValueError):
    """The catalog or requested challenge cannot be used."""


def load_catalog(root: Traversable | None = None) -> tuple[Challenge, ...]:
    """Load the bundled catalog in ID order, rejecting invalid entries."""
    if root is None:
        root = files("patchlab").joinpath("data", "challenges", "python")
    challenges: dict[str, Challenge] = {}
    try:
        directories = sorted(
            (path for path in root.iterdir() if path.is_dir()), key=lambda p: p.name
        )
        for directory in directories:
            try:
                challenge = read_manifest(directory.joinpath("challenge.toml"))
            except ManifestValidationError as exc:
                raise CatalogError(f"Catalog error in {directory.name}: {exc}") from exc
            if challenge.id in challenges:
                raise CatalogError(f"Catalog error: duplicate challenge ID {challenge.id}")
            challenges[challenge.id] = challenge
    except OSError as exc:
        raise CatalogError("Cannot read the bundled challenge catalog") from exc
    return tuple(challenges[key] for key in sorted(challenges))


def find_challenge(challenges: tuple[Challenge, ...], challenge_id: str) -> Challenge:
    """Find a challenge by its validated ID."""
    if not is_challenge_id(challenge_id):
        raise CatalogError("Invalid challenge ID. Use a value such as PY-001.")
    for challenge in challenges:
        if challenge.id == challenge_id:
            return challenge
    raise CatalogError(f"Unknown challenge ID: {challenge_id}")


def bundled_challenge_directory(challenge_id: str) -> Traversable:
    """Locate the reviewed package resources for a validated challenge ID."""
    if not is_challenge_id(challenge_id):
        raise CatalogError("Invalid challenge ID. Use a value such as PY-001.")
    directory = files("patchlab").joinpath("data", "challenges", "python", challenge_id.lower())
    try:
        manifest = read_manifest(directory.joinpath("challenge.toml"))
    except ManifestValidationError as exc:
        raise CatalogError(f"Cannot read bundled resources for {challenge_id}") from exc
    if manifest.id != challenge_id:
        raise CatalogError(f"Bundled resource ID does not match {challenge_id}")
    return directory
